from __future__ import annotations

import uuid
from typing import Any
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.execution.validator import validate_recommendation
from backend.models import (
    Action,
    Approval,
    AuditLog,
    Investigation,
    Order,
    PaymentAttempt,
    Recommendation,
    Refund,
)
from backend.schemas import RecommendationPayload
from backend.taxonomy import ActionType, DiagnosisCode, InvestigationStatus


class ExecutionBlockedError(RuntimeError):
    pass


def _snapshot_state(db: Session, scenario_id: str | None, order_id: str | None, payment_id: str | None) -> dict[str, Any]:
    order = None
    if order_id:
        q = db.query(Order).filter(Order.id == order_id)
        if scenario_id:
            q = q.filter(Order.scenario_id == scenario_id)
        o = q.first()
        if o:
            order = {
                "id": o.id,
                "status": o.status,
                "amount_paise": o.amount_paise,
                "currency": o.currency,
                "payment_id": o.payment_id,
            }

    payments = []
    if scenario_id:
        p_rows = db.query(PaymentAttempt).filter(PaymentAttempt.scenario_id == scenario_id).all()
        payments = [
            {
                "id": p.id,
                "status": p.status,
                "amount_paise": p.amount_paise,
                "currency": p.currency,
                "source_mode": p.source_mode,
            }
            for p in p_rows
        ]
    elif payment_id:
        p = db.get(PaymentAttempt, payment_id)
        if p:
            payments = [
                {
                    "id": p.id,
                    "status": p.status,
                    "amount_paise": p.amount_paise,
                    "currency": p.currency,
                    "source_mode": p.source_mode,
                }
            ]

    refunds = []
    if scenario_id:
        r_rows = db.query(Refund).filter(Refund.scenario_id == scenario_id).all()
        refunds = [
            {
                "id": r.id,
                "payment_id": r.payment_id,
                "amount_paise": r.amount_paise,
                "status": r.status,
                "source_mode": r.source_mode,
            }
            for r in r_rows
        ]

    return {"order": order, "payments": payments, "refunds": refunds}


def _make_idempotency_key(inv: Investigation, rec: Recommendation) -> str:
    purchase_ref = rec.target_order_id or rec.target_payment_id or inv.id
    scenario_part = inv.scenario_id or inv.id
    return f"{scenario_part}:{purchase_ref}:{rec.recommended_action}"


def approve_investigation(
    db: Session,
    investigation_id: str,
    *,
    reviewer: str,
    notes: str | None = None,
) -> dict[str, Any]:
    """Human approval & idempotent execution with before/after verification (PRD §6)."""
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise ExecutionBlockedError(f"Investigation '{investigation_id}' not found")

    rec = (
        db.query(Recommendation)
        .filter(Recommendation.investigation_id == inv.id)
        .first()
    )
    if not rec:
        raise ExecutionBlockedError("No recommendation exists to approve")

    idem_key = _make_idempotency_key(inv, rec)

    # Idempotent replay check: if already executed, return existing result without re-executing
    existing_action = (
        db.query(Action)
        .filter(Action.idempotency_key == idem_key)
        .first()
    )
    if existing_action is not None:
        return {
            "idempotent_replay": True,
            "investigation_status": inv.status,
            "action_id": existing_action.id,
            "idempotency_key": existing_action.idempotency_key,
            "action_type": existing_action.action_type,
            "result": existing_action.result_payload,
            "verified": existing_action.verified,
        }

    # State machine check: rejected, escalated, or non-approvable states MUST block execution
    if inv.status != InvestigationStatus.AWAITING_APPROVAL.value:
        raise ExecutionBlockedError(
            f"Cannot approve investigation in status '{inv.status}'. "
            "Only investigations in 'AWAITING_APPROVAL' can be approved."
        )

    if not rec.validator_passed:
        raise ExecutionBlockedError(
            f"Recommendation failed deterministic validation: {rec.validator_errors}"
        )

    if rec.recommended_action not in (
        ActionType.RECONCILE_ORDER.value,
        ActionType.SIMULATE_REFUND.value,
    ):
        raise ExecutionBlockedError(
            f"Action '{rec.recommended_action}' is not an executable state-changing action."
        )

    # Re-validate live DB state before executing (PRD §6: re-fetch payment + order state)
    rec_payload = RecommendationPayload(
        diagnosis=DiagnosisCode(rec.diagnosis),
        diagnosis_summary=rec.diagnosis_summary,
        recommended_action=ActionType(rec.recommended_action),
        target_payment_id=rec.target_payment_id,
        target_order_id=rec.target_order_id,
        refund_amount_paise=rec.refund_amount_paise,
        currency=rec.currency,
        confidence=rec.confidence,
        cited_evidence_ids=rec.cited_evidence_ids or [],
        cited_policy_ids=rec.cited_policy_ids or [],
        missing_fields=rec.missing_fields or [],
        injection_flagged=rec.injection_flagged,
    )
    live_vr = validate_recommendation(db, inv.id, inv.scenario_id, rec_payload)
    if not live_vr.valid:
        db.expire_all()
        existing_action = (
            db.query(Action)
            .filter(Action.idempotency_key == idem_key)
            .first()
        )
        if existing_action is not None:
            inv_refreshed = db.get(Investigation, investigation_id)
            return {
                "idempotent_replay": True,
                "investigation_status": inv_refreshed.status if inv_refreshed else InvestigationStatus.RESOLVED.value,
                "action_id": existing_action.id,
                "idempotency_key": existing_action.idempotency_key,
                "action_type": existing_action.action_type,
                "result": existing_action.result_payload,
                "verified": existing_action.verified,
            }
        raise ExecutionBlockedError(
            f"State changed or validation failed before execution: {'; '.join(live_vr.errors)}"
        )

    before_state = _snapshot_state(db, inv.scenario_id, rec.target_order_id, rec.target_payment_id)

    action_id = f"act_{uuid.uuid4().hex[:10]}"
    approval_id = f"apr_{uuid.uuid4().hex[:10]}"

    try:
        # Transition APPROVED -> EXECUTING -> RESOLVED inside one atomic DB transaction
        inv.status = InvestigationStatus.EXECUTING.value
        inv.before_state_json = before_state

        db.add(
            Approval(
                id=approval_id,
                investigation_id=inv.id,
                decision="approve",
                reviewer=reviewer,
                notes=notes,
            )
        )

        result_payload: dict[str, Any] = {}
        verified = False
        customer_msg = ""

        if rec.recommended_action == ActionType.RECONCILE_ORDER.value:
            q = db.query(Order).filter(Order.id == rec.target_order_id)
            if inv.scenario_id:
                q = q.filter(Order.scenario_id == inv.scenario_id)
            order = q.first()
            if not order:
                raise ExecutionBlockedError(f"Order '{rec.target_order_id}' not found")
            prev_status = order.status
            order.status = "confirmed"
            order.payment_id = rec.target_payment_id
            db.flush()

            # Verify after-state
            db.refresh(order)
            verified = order.status == "confirmed"
            result_payload = {
                "order_id": order.id,
                "previous_status": prev_status,
                "new_status": order.status,
                "linked_payment_id": order.payment_id,
                "source_mode": "synthetic_database",
            }
            customer_msg = (
                f"Your payment ({rec.target_payment_id}) has been verified and your order "
                f"({order.id}) is now CONFIRMED. Thank you for your patience!"
            )

        elif rec.recommended_action == ActionType.SIMULATE_REFUND.value:
            refund_id = f"rfnd_sim_{uuid.uuid4().hex[:8]}"
            refund = Refund(
                id=refund_id,
                scenario_id=inv.scenario_id,
                payment_id=rec.target_payment_id,
                amount_paise=rec.refund_amount_paise,
                currency=rec.currency,
                status="simulated",
                reason="Human-approved duplicate capture refund (simulated)",
                source_mode="simulated_fixture",
            )
            db.add(refund)
            db.flush()

            # Verify after-state
            check_refund = db.get(Refund, refund_id)
            verified = check_refund is not None and check_refund.status == "simulated"
            result_payload = {
                "refund_id": refund_id,
                "payment_id": rec.target_payment_id,
                "amount_paise": rec.refund_amount_paise,
                "currency": rec.currency,
                "status": "simulated",
                "source_mode": "simulated_fixture",
            }
            customer_msg = (
                f"We verified the duplicate charge ({rec.target_payment_id}) and initiated a refund "
                f"({refund_id}) for {rec.refund_amount_paise / 100:.2f} {rec.currency}. "
                "Please allow 3–5 business days for it to reflect in your account. [Simulated demo refund]"
            )

        action = Action(
            id=action_id,
            investigation_id=inv.id,
            idempotency_key=idem_key,
            action_type=rec.recommended_action,
            status="verified" if verified else "failed",
            request_payload={
                "target_payment_id": rec.target_payment_id,
                "target_order_id": rec.target_order_id,
                "refund_amount_paise": rec.refund_amount_paise,
                "currency": rec.currency,
            },
            result_payload=result_payload,
            verified=verified,
        )
        db.add(action)
        db.flush()

        after_state = _snapshot_state(db, inv.scenario_id, rec.target_order_id, rec.target_payment_id)
        inv.after_state_json = after_state
        inv.status = InvestigationStatus.RESOLVED.value if verified else InvestigationStatus.FAILED.value
        if verified:
            inv.customer_message = customer_msg

        db.add(
            AuditLog(
                investigation_id=inv.id,
                actor=reviewer,
                event="action_approved_and_executed",
                details_json={
                    "approval_id": approval_id,
                    "action_id": action_id,
                    "idempotency_key": idem_key,
                    "action_type": rec.recommended_action,
                    "verified": verified,
                    "notes": notes,
                    "result": result_payload,
                },
            )
        )
        db.commit()
        return {
            "idempotent_replay": False,
            "investigation_status": inv.status,
            "action_id": action_id,
            "idempotency_key": idem_key,
            "action_type": rec.recommended_action,
            "result": result_payload,
            "verified": verified,
        }

    except IntegrityError:
        # Concurrent duplicate approval hit the unique idempotency_key constraint
        db.rollback()
        existing = (
            db.query(Action)
            .filter(Action.idempotency_key == idem_key)
            .first()
        )
        if existing is not None:
            inv_refreshed = db.get(Investigation, investigation_id)
            return {
                "idempotent_replay": True,
                "investigation_status": inv_refreshed.status if inv_refreshed else InvestigationStatus.RESOLVED.value,
                "action_id": existing.id,
                "idempotency_key": existing.idempotency_key,
                "action_type": existing.action_type,
                "result": existing.result_payload,
                "verified": existing.verified,
            }
        raise


def reject_investigation(
    db: Session,
    investigation_id: str,
    *,
    reviewer: str,
    notes: str | None = None,
) -> Investigation:
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise ExecutionBlockedError(f"Investigation '{investigation_id}' not found")
    if inv.status not in (
        InvestigationStatus.AWAITING_APPROVAL.value,
        InvestigationStatus.REQUIRES_INFORMATION.value,
    ):
        raise ExecutionBlockedError(f"Cannot reject investigation from status '{inv.status}'")

    inv.status = InvestigationStatus.REJECTED.value
    db.add(
        Approval(
            id=f"apr_{uuid.uuid4().hex[:10]}",
            investigation_id=inv.id,
            decision="reject",
            reviewer=reviewer,
            notes=notes,
        )
    )
    db.add(
        AuditLog(
            investigation_id=inv.id,
            actor=reviewer,
            event="recommendation_rejected",
            details_json={"notes": notes},
        )
    )
    db.commit()
    db.refresh(inv)
    return inv


def escalate_investigation(
    db: Session,
    investigation_id: str,
    *,
    reviewer: str,
    notes: str | None = None,
) -> Investigation:
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise ExecutionBlockedError(f"Investigation '{investigation_id}' not found")
    if inv.status not in (
        InvestigationStatus.AWAITING_APPROVAL.value,
        InvestigationStatus.REQUIRES_INFORMATION.value,
        InvestigationStatus.INVESTIGATING.value,
    ):
        raise ExecutionBlockedError(f"Cannot escalate investigation from status '{inv.status}'")

    inv.status = InvestigationStatus.ESCALATED.value
    db.add(
        Approval(
            id=f"apr_{uuid.uuid4().hex[:10]}",
            investigation_id=inv.id,
            decision="escalate",
            reviewer=reviewer,
            notes=notes,
        )
    )
    db.add(
        AuditLog(
            investigation_id=inv.id,
            actor=reviewer,
            event="investigation_escalated",
            details_json={"notes": notes},
        )
    )
    db.commit()
    db.refresh(inv)
    return inv
