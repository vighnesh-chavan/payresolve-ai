from __future__ import annotations

import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.agent.runner import run_investigation
from backend.config import settings
from backend.database import SessionLocal, get_db, init_db
from backend.execution.executor import (
    ExecutionBlockedError,
    approve_investigation,
    escalate_investigation,
    reject_investigation,
)
from backend.models import (
    Action,
    AgentExecution,
    ApplicationLog,
    Approval,
    AuditLog,
    DecisionAssessment,
    Evidence,
    Investigation,
    Order,
    PaymentAttempt,
    Recommendation,
    Refund,
    Scenario,
    WebhookEvent,
)
from backend.policies.policy_docs import POLICIES, POLICY_BY_ID
from backend.scenarios.generator import (
    ScenarioGenerationError,
    generate_scenario_with_gemini,
)
from backend.scenarios.presets import seed_presets
from backend.schemas import ReviewDecisionRequest, ScenarioGenerateRequest
from backend.security import require_demo_token, scenario_rate_limiter
from backend.taxonomy import InvestigationStatus


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_presets(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="PayResolve AI — MVP",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _receipt_url(receipt_path: str | None) -> str | None:
    if not receipt_path:
        return None
    name = Path(receipt_path).name
    return f"/api/receipts/{name}"


def _serialize_scenario(
    db: Session,
    s: Scenario,
    *,
    payments: list[PaymentAttempt] | None = None,
    orders: list[Order] | None = None,
    webhooks: list[WebhookEvent] | None = None,
    refunds: list[Refund] | None = None,
) -> dict[str, Any]:
    if payments is None:
        payments = db.query(PaymentAttempt).filter(PaymentAttempt.scenario_id == s.id).all()
    if orders is None:
        orders = db.query(Order).filter(Order.scenario_id == s.id).all()
    if webhooks is None:
        webhooks = db.query(WebhookEvent).filter(WebhookEvent.scenario_id == s.id).all()
    if refunds is None:
        refunds = db.query(Refund).filter(Refund.scenario_id == s.id).all()
    return {
        "id": s.id,
        "title": s.title,
        "type": s.type,
        "underlying_type": s.underlying_type,
        "is_preset": s.is_preset,
        "is_ai_generated": s.is_ai_generated,
        "source_mode": s.source_mode,
        "complaint_text": s.complaint_text,
        "customer_name": s.customer_name,
        "customer_tone": s.customer_tone,
        "item_name": s.item_name,
        "amount_paise": s.amount_paise,
        "currency": s.currency,
        "receipt_url": _receipt_url(s.receipt_path),
        "receipt_style": s.receipt_style,
        "expected_diagnosis": s.expected_diagnosis,
        "expected_action": s.expected_action,
        "preview_records": {
            "payments": [
                {
                    "id": p.id,
                    "status": p.status,
                    "amount_paise": p.amount_paise,
                    "method": p.method,
                    "source_mode": p.source_mode,
                }
                for p in payments
            ],
            "orders": [
                {
                    "id": o.id,
                    "status": o.status,
                    "amount_paise": o.amount_paise,
                    "source_mode": o.source_mode,
                }
                for o in orders
            ],
            "webhooks": [
                {
                    "event_type": w.event_type,
                    "processed": w.processed,
                    "error_message": w.error_message,
                    "source_mode": w.source_mode,
                }
                for w in webhooks
            ],
            "refunds": [
                {
                    "id": r.id,
                    "status": r.status,
                    "amount_paise": r.amount_paise,
                    "source_mode": r.source_mode,
                }
                for r in refunds
            ],
        },
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _serialize_scenarios_batch(db: Session, rows: list[Scenario]) -> list[dict[str, Any]]:
    if not rows:
        return []
    ids = [s.id for s in rows]
    payments_by_scn: dict[str, list[PaymentAttempt]] = defaultdict(list)
    for p in db.query(PaymentAttempt).filter(PaymentAttempt.scenario_id.in_(ids)).all():
        payments_by_scn[p.scenario_id].append(p)
    orders_by_scn: dict[str, list[Order]] = defaultdict(list)
    for o in db.query(Order).filter(Order.scenario_id.in_(ids)).all():
        orders_by_scn[o.scenario_id].append(o)
    webhooks_by_scn: dict[str, list[WebhookEvent]] = defaultdict(list)
    for w in db.query(WebhookEvent).filter(WebhookEvent.scenario_id.in_(ids)).all():
        webhooks_by_scn[w.scenario_id].append(w)
    refunds_by_scn: dict[str, list[Refund]] = defaultdict(list)
    for r in db.query(Refund).filter(Refund.scenario_id.in_(ids)).all():
        refunds_by_scn[r.scenario_id].append(r)

    return [
        _serialize_scenario(
            db,
            s,
            payments=payments_by_scn.get(s.id, []),
            orders=orders_by_scn.get(s.id, []),
            webhooks=webhooks_by_scn.get(s.id, []),
            refunds=refunds_by_scn.get(s.id, []),
        )
        for s in rows
    ]


def _serialize_investigation(db: Session, inv: Investigation) -> dict[str, Any]:
    scenario = db.get(Scenario, inv.scenario_id) if inv.scenario_id else None
    evidence_rows = (
        db.query(Evidence)
        .filter(Evidence.investigation_id == inv.id)
        .order_by(Evidence.retrieved_at.asc())
        .all()
    )
    timeline_rows = (
        db.query(AgentExecution)
        .filter(AgentExecution.investigation_id == inv.id)
        .order_by(AgentExecution.step_index.asc())
        .all()
    )
    rec = (
        db.query(Recommendation)
        .filter(Recommendation.investigation_id == inv.id)
        .first()
    )
    dec = (
        db.query(DecisionAssessment)
        .filter(DecisionAssessment.investigation_id == inv.id)
        .first()
    )
    approvals = (
        db.query(Approval)
        .filter(Approval.investigation_id == inv.id)
        .order_by(Approval.created_at.asc())
        .all()
    )
    actions = (
        db.query(Action)
        .filter(Action.investigation_id == inv.id)
        .order_by(Action.executed_at.asc())
        .all()
    )
    audit_rows = (
        db.query(AuditLog)
        .filter(AuditLog.investigation_id == inv.id)
        .order_by(AuditLog.created_at.asc())
        .all()
    )

    scenario_check = None
    if scenario and rec:
        diag_match = rec.diagnosis == scenario.expected_diagnosis
        action_match = rec.recommended_action == scenario.expected_action
        scenario_check = {
            "expected_diagnosis": scenario.expected_diagnosis,
            "expected_action": scenario.expected_action,
            "actual_diagnosis": rec.diagnosis,
            "actual_action": rec.recommended_action,
            "matched": diag_match and action_match,
        }

    return {
        "id": inv.id,
        "scenario_id": inv.scenario_id,
        "scenario_title": scenario.title if scenario else None,
        "scenario_type": scenario.type if scenario else None,
        "is_ai_generated": scenario.is_ai_generated if scenario else False,
        "status": inv.status,
        "complaint_text": inv.complaint_text,
        "customer_name": inv.customer_name,
        "provided_payment_id": inv.provided_payment_id,
        "provided_order_id": inv.provided_order_id,
        "receipt_url": _receipt_url(inv.receipt_path),
        "extracted_receipt": inv.extracted_receipt_json,
        "injection_detected": inv.injection_detected,
        "injection_notes": inv.injection_notes,
        "evidence_hash": inv.evidence_hash,
        "before_state": inv.before_state_json,
        "after_state": inv.after_state_json,
        "customer_message": inv.customer_message,
        "duration_ms": inv.duration_ms,
        "error_message": inv.error_message,
        "created_at": inv.created_at.isoformat() if inv.created_at else None,
        "updated_at": inv.updated_at.isoformat() if inv.updated_at else None,
        "evidence": [
            {
                "id": e.id.split(":")[-1],
                "evidence_type": e.evidence_type,
                "source_mode": e.source_mode,
                "verified": e.verified,
                "summary": e.summary,
                "payload": e.payload_json,
                "retrieved_at": e.retrieved_at.isoformat() if e.retrieved_at else None,
            }
            for e in evidence_rows
        ],
        "timeline": [
            {
                "id": t.id,
                "step_index": t.step_index,
                "agent_name": t.agent_name,
                "tool_name": t.tool_name,
                "status": t.status,
                "duration_ms": t.duration_ms,
                "input": t.input_json,
                "output": t.output_json,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in timeline_rows
        ],
        "recommendation": (
            {
                "id": rec.id,
                "diagnosis": rec.diagnosis,
                "diagnosis_summary": rec.diagnosis_summary,
                "recommended_action": rec.recommended_action,
                "target_payment_id": rec.target_payment_id,
                "target_order_id": rec.target_order_id,
                "refund_amount_paise": rec.refund_amount_paise,
                "currency": rec.currency,
                "confidence": rec.confidence,
                "cited_evidence_ids": rec.cited_evidence_ids,
                "cited_policy_ids": rec.cited_policy_ids,
                "cited_policies": [
                    {
                        "id": pid,
                        "title": POLICY_BY_ID[pid].title,
                        "summary": POLICY_BY_ID[pid].summary,
                    }
                    for pid in (rec.cited_policy_ids or [])
                    if pid in POLICY_BY_ID
                ],
                "missing_fields": rec.missing_fields,
                "injection_flagged": rec.injection_flagged,
                "validator_passed": rec.validator_passed,
                "validator_errors": rec.validator_errors,
            }
            if rec
            else None
        ),
        "scenario_check": scenario_check,
        "decision_assessment": (
            {
                "id": dec.id,
                "model_name": dec.model_name,
                "mode": dec.mode,
                "injection_probability": dec.injection_probability,
                "evidence_support_probability": dec.evidence_support_probability,
                "calibrated_diagnosis": dec.calibrated_diagnosis,
                "calibrated_diagnosis_confidence": dec.calibrated_diagnosis_confidence,
                "diagnosis_probabilities": dec.diagnosis_probabilities_json,
                "financial_risk_score": dec.financial_risk_score,
                "agrees_with_agent": dec.agrees_with_agent,
                "created_at": dec.created_at.isoformat() if dec.created_at else None,
            }
            if dec
            else None
        ),
        "approvals": [
            {
                "id": a.id,
                "decision": a.decision,
                "reviewer": a.reviewer,
                "notes": a.notes,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in approvals
        ],
        "actions": [
            {
                "id": act.id,
                "idempotency_key": act.idempotency_key,
                "action_type": act.action_type,
                "status": act.status,
                "result": act.result_payload,
                "verified": act.verified,
                "executed_at": act.executed_at.isoformat() if act.executed_at else None,
            }
            for act in actions
        ],
        "audit_logs": [
            {
                "id": al.id,
                "actor": al.actor,
                "event": al.event,
                "details": al.details_json,
                "created_at": al.created_at.isoformat() if al.created_at else None,
            }
            for al in audit_rows
        ],
    }


def _background_run_investigation(investigation_id: str) -> None:
    db = SessionLocal()
    try:
        run_investigation(db, investigation_id, use_live_adk=True)
    finally:
        db.close()


# --- Health & Dashboard ---

@app.get("/health")
def health():
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key),
        "gemini_model": settings.gemini_model,
        "gemini_embedding_model": settings.gemini_embedding_model,
        "gemini_decision_model": settings.gemini_decision_model,
        "razorpay_test_configured": bool(settings.razorpay_key_id and settings.razorpay_key_secret),
    }


@app.get("/api/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    investigations = (
        db.query(Investigation)
        .order_by(Investigation.created_at.desc())
        .limit(50)
        .all()
    )
    scenarios_count = db.query(Scenario).count()
    counts = {
        "total": len(investigations),
        "awaiting_approval": sum(1 for i in investigations if i.status == InvestigationStatus.AWAITING_APPROVAL.value),
        "resolved": sum(1 for i in investigations if i.status == InvestigationStatus.RESOLVED.value),
        "escalated": sum(1 for i in investigations if i.status == InvestigationStatus.ESCALATED.value),
        "requires_information": sum(1 for i in investigations if i.status == InvestigationStatus.REQUIRES_INFORMATION.value),
        "rejected": sum(1 for i in investigations if i.status == InvestigationStatus.REJECTED.value),
        "scenarios_total": scenarios_count,
    }
    inv_ids = [inv.id for inv in investigations]
    scn_ids = list({inv.scenario_id for inv in investigations if inv.scenario_id})
    recs_by_inv = (
        {
            r.investigation_id: r
            for r in db.query(Recommendation).filter(Recommendation.investigation_id.in_(inv_ids)).all()
        }
        if inv_ids
        else {}
    )
    scns_by_id = (
        {
            s.id: s
            for s in db.query(Scenario).filter(Scenario.id.in_(scn_ids)).all()
        }
        if scn_ids
        else {}
    )

    items = []
    for inv in investigations:
        rec = recs_by_inv.get(inv.id)
        scn = scns_by_id.get(inv.scenario_id) if inv.scenario_id else None
        items.append(
            {
                "id": inv.id,
                "scenario_id": inv.scenario_id,
                "scenario_title": scn.title if scn else "Manual Investigation",
                "scenario_type": scn.type if scn else None,
                "is_ai_generated": scn.is_ai_generated if scn else False,
                "customer_name": inv.customer_name or "Unknown",
                "status": inv.status,
                "diagnosis": rec.diagnosis if rec else None,
                "recommended_action": rec.recommended_action if rec else None,
                "injection_detected": inv.injection_detected,
                "duration_ms": inv.duration_ms,
                "created_at": inv.created_at.isoformat() if inv.created_at else None,
            }
        )
    return {
        "counts": counts,
        "investigations": items,
        "policies_count": len(POLICIES),
    }


# --- Scenarios (M1) ---

@app.get("/api/scenarios")
def list_scenarios(db: Session = Depends(get_db)):
    rows = (
        db.query(Scenario)
        .order_by(Scenario.is_preset.desc(), Scenario.created_at.desc())
        .all()
    )
    return {"scenarios": _serialize_scenarios_batch(db, rows)}


@app.post("/api/scenarios/generate")
def generate_scenario(
    req: ScenarioGenerateRequest,
    request: Request,
    _reviewer: str = Depends(require_demo_token),
    db: Session = Depends(get_db),
):
    scenario_rate_limiter.check_and_record(request)
    try:
        scn = generate_scenario_with_gemini(db, req)
    except ScenarioGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )
    return {"scenario": _serialize_scenario(db, scn)}


@app.get("/api/receipts/{filename}")
def get_receipt_image(filename: str):
    safe_name = Path(filename).name
    path = settings.receipt_dir / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Receipt not found")
    return FileResponse(path, media_type="image/png")


# --- Investigations (M2–M9) ---

MAX_RECEIPT_BYTES = 10 * 1024 * 1024


@app.post("/api/investigations")
async def create_investigation(
    scenario_id: str | None = Form(default=None),
    complaint_text: str | None = Form(default=None),
    customer_name: str | None = Form(default=None),
    provided_payment_id: str | None = Form(default=None),
    provided_order_id: str | None = Form(default=None),
    receipt_file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    inv_id = f"inv_{uuid.uuid4().hex[:10]}"
    receipt_path: str | None = None

    if scenario_id:
        scn = db.get(Scenario, scenario_id)
        if not scn:
            raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found")
        complaint = complaint_text or scn.complaint_text
        cust = customer_name or scn.customer_name
        receipt_path = scn.receipt_path
        first_pay = db.query(PaymentAttempt).filter(PaymentAttempt.scenario_id == scn.id).first()
        first_ord = db.query(Order).filter(Order.scenario_id == scn.id).first()
        pay_id = provided_payment_id or (first_pay.id if first_pay else None)
        ord_id = provided_order_id or (first_ord.id if first_ord else None)
    else:
        if not complaint_text or len(complaint_text.strip()) < 5:
            raise HTTPException(status_code=400, detail="complaint_text is required when no scenario_id is selected")
        complaint = complaint_text.strip()
        cust = customer_name or "Customer"
        pay_id = provided_payment_id
        ord_id = provided_order_id

    if receipt_file is not None and receipt_file.filename:
        ext = Path(receipt_file.filename).suffix.lower() or ".png"
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            raise HTTPException(status_code=400, detail="Only PNG/JPG/WEBP receipt images are supported")
        out_path = settings.receipt_dir / f"{inv_id}{ext}"
        content = await receipt_file.read(MAX_RECEIPT_BYTES + 1)
        if len(content) > MAX_RECEIPT_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Receipt image exceeds maximum allowed size of 10 MB",
            )
        out_path.write_bytes(content)
        receipt_path = str(out_path)

    inv = Investigation(
        id=inv_id,
        scenario_id=scenario_id,
        status=InvestigationStatus.CREATED.value,
        complaint_text=complaint,
        customer_name=cust,
        provided_payment_id=pay_id,
        provided_order_id=ord_id,
        receipt_path=receipt_path,
    )
    db.add(inv)
    db.flush()
    db.add(
        AuditLog(
            investigation_id=inv.id,
            actor="user",
            event="investigation_created",
            details_json={"scenario_id": scenario_id},
        )
    )
    db.commit()
    db.refresh(inv)
    return {"investigation": _serialize_investigation(db, inv)}


@app.post("/api/investigations/{investigation_id}/start")
def start_investigation(
    investigation_id: str,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    if sync:
        run_investigation(db, investigation_id, use_live_adk=True)
        db.refresh(inv)
        return {"investigation": _serialize_investigation(db, inv)}

    inv.status = InvestigationStatus.INVESTIGATING.value
    db.commit()
    # Note: reset status back to CREATED right before background task calls run_investigation
    # or let background task start cleanly. We pass CREATED so run_investigation validates state.
    inv.status = InvestigationStatus.CREATED.value
    db.commit()
    background_tasks.add_task(_background_run_investigation, investigation_id)
    return {"started": True, "investigation_id": investigation_id, "status": InvestigationStatus.INVESTIGATING.value}


@app.get("/api/investigations/{investigation_id}")
def get_investigation(investigation_id: str, db: Session = Depends(get_db)):
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return {"investigation": _serialize_investigation(db, inv)}


@app.post("/api/investigations/{investigation_id}/approve")
def api_approve(
    investigation_id: str,
    body: ReviewDecisionRequest | None = None,
    reviewer: str = Depends(require_demo_token),
    db: Session = Depends(get_db),
):
    try:
        res = approve_investigation(
            db,
            investigation_id,
            reviewer=reviewer,
            notes=body.notes if body else None,
        )
        inv = db.get(Investigation, investigation_id)
        return {
            "execution": res,
            "investigation": _serialize_investigation(db, inv) if inv else None,
        }
    except ExecutionBlockedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@app.post("/api/investigations/{investigation_id}/reject")
def api_reject(
    investigation_id: str,
    body: ReviewDecisionRequest | None = None,
    reviewer: str = Depends(require_demo_token),
    db: Session = Depends(get_db),
):
    try:
        inv = reject_investigation(
            db,
            investigation_id,
            reviewer=reviewer,
            notes=body.notes if body else None,
        )
        return {"investigation": _serialize_investigation(db, inv)}
    except ExecutionBlockedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@app.post("/api/investigations/{investigation_id}/escalate")
def api_escalate(
    investigation_id: str,
    body: ReviewDecisionRequest | None = None,
    reviewer: str = Depends(require_demo_token),
    db: Session = Depends(get_db),
):
    try:
        inv = escalate_investigation(
            db,
            investigation_id,
            reviewer=reviewer,
            notes=body.notes if body else None,
        )
        return {"investigation": _serialize_investigation(db, inv)}
    except ExecutionBlockedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@app.get("/api/investigations/{investigation_id}/audit")
def get_investigation_audit(investigation_id: str, db: Session = Depends(get_db)):
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.investigation_id == investigation_id)
        .order_by(AuditLog.created_at.asc())
        .all()
    )
    return {
        "investigation_id": investigation_id,
        "status": inv.status,
        "before_state": inv.before_state_json,
        "after_state": inv.after_state_json,
        "audit_logs": [
            {
                "id": l.id,
                "actor": l.actor,
                "event": l.event,
                "details": l.details_json,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
    }


@app.post("/api/admin/reset")
def admin_reset(
    _reviewer: str = Depends(require_demo_token),
    db: Session = Depends(get_db),
):
    """Resets demo database back to clean preset fixtures (PRD §8)."""
    for model in (
        AuditLog,
        Action,
        Approval,
        DecisionAssessment,
        Recommendation,
        AgentExecution,
        Evidence,
        Investigation,
        ApplicationLog,
        WebhookEvent,
        Refund,
        Order,
        PaymentAttempt,
        Scenario,
    ):
        db.query(model).delete()
    db.commit()
    seed_presets(db)
    return {"reset": True, "presets_seeded": db.query(Scenario).count()}


# --- Serve built React frontend if present ---
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        if full_path:
            dist_root = FRONTEND_DIST.resolve()
            candidate = (FRONTEND_DIST / full_path).resolve()
            if candidate.is_file() and dist_root in candidate.parents:
                return FileResponse(candidate)
            if full_path == "favicon.ico":
                fav_png = FRONTEND_DIST / "favicon.png"
                if fav_png.is_file():
                    return FileResponse(fav_png, media_type="image/png")
        index_file = FRONTEND_DIST / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built")
