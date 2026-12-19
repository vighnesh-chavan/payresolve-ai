from __future__ import annotations

from dataclasses import dataclass, field
from sqlalchemy.orm import Session

from backend.models import ApplicationLog, Evidence, Order, PaymentAttempt, Refund, WebhookEvent
from backend.policies.policy_docs import POLICY_BY_ID
from backend.schemas import RecommendationPayload
from backend.taxonomy import ActionType, DiagnosisCode


@dataclass
class RecommendationValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)


def validate_recommendation(
    db: Session,
    investigation_id: str,
    scenario_id: str | None,
    rec: RecommendationPayload,
) -> RecommendationValidationResult:
    """Deterministic backend validator independent of the LLM (PRD §5 & §6)."""
    errors: list[str] = []

    # 1. Verify cited evidence IDs actually exist for this investigation
    ev_rows = (
        db.query(Evidence)
        .filter(Evidence.investigation_id == investigation_id)
        .all()
    )
    known_ev_short_ids = {row.id.split(":")[-1] for row in ev_rows}
    if not rec.cited_evidence_ids:
        errors.append("Recommendation must cite at least one evidence_id")
    else:
        for ev_id in rec.cited_evidence_ids:
            if ev_id not in known_ev_short_ids:
                errors.append(f"Cited evidence_id '{ev_id}' does not exist in this investigation")

    # 2. Verify cited policy IDs exist
    if not rec.cited_policy_ids:
        errors.append("Recommendation must cite at least one policy_id")
    else:
        for pol_id in rec.cited_policy_ids:
            if pol_id.upper() not in POLICY_BY_ID:
                errors.append(f"Cited policy_id '{pol_id}' does not exist")

    # Helper queries scoped to scenario_id
    def _payments():
        q = db.query(PaymentAttempt)
        if scenario_id:
            q = q.filter(PaymentAttempt.scenario_id == scenario_id)
        return q.all()

    def _orders():
        q = db.query(Order)
        if scenario_id:
            q = q.filter(Order.scenario_id == scenario_id)
        return q.all()

    def _refunds():
        q = db.query(Refund)
        if scenario_id:
            q = q.filter(Refund.scenario_id == scenario_id)
        return q.all()

    def _webhooks():
        q = db.query(WebhookEvent)
        if scenario_id:
            q = q.filter(WebhookEvent.scenario_id == scenario_id)
        return q.all()

    def _app_logs():
        q = db.query(ApplicationLog)
        if scenario_id:
            q = q.filter(ApplicationLog.scenario_id == scenario_id)
        return q.all()

    payments = _payments() if scenario_id else []
    orders = _orders() if scenario_id else []
    refunds = _refunds() if scenario_id else []
    webhooks = _webhooks() if scenario_id else []
    app_logs = _app_logs() if scenario_id else []

    # 3. Action-specific deterministic safety checks
    if rec.recommended_action == ActionType.RECONCILE_ORDER:
        target_order = next((o for o in orders if o.id == rec.target_order_id), None)
        target_pay = next((p for p in payments if p.id == rec.target_payment_id), None)
        if not target_pay or target_pay.status != "captured":
            errors.append("reconcile_order requires a verified captured payment")
        if not target_order:
            errors.append("reconcile_order requires a verified order record")
        elif target_order.status not in ("failed", "pending"):
            errors.append(f"Order '{target_order.id}' is in status '{target_order.status}' and not eligible for reconciliation")
        if target_pay and target_order:
            if target_pay.amount_paise != target_order.amount_paise:
                errors.append(
                    f"Amount mismatch: payment={target_pay.amount_paise} vs order={target_order.amount_paise}"
                )
            if target_pay.currency != target_order.currency:
                errors.append(
                    f"Currency mismatch: payment={target_pay.currency} vs order={target_order.currency}"
                )
        if target_pay and any(r.payment_id == target_pay.id for r in refunds):
            errors.append(f"Conflicting refund already exists for payment '{target_pay.id}'")
        if rec.diagnosis == DiagnosisCode.WEBHOOK_PROCESSING_FAILURE:
            has_wh_err = any((not w.processed and w.error_message) for w in webhooks)
            has_app_err = any(l.level.upper() == "ERROR" for l in app_logs)
            if not (has_wh_err or has_app_err):
                errors.append("Cannot claim webhook_processing_failure without webhook or application error logs")

    elif rec.recommended_action == ActionType.SIMULATE_REFUND:
        target_pay = next((p for p in payments if p.id == rec.target_payment_id), None)
        captured_pays = [p for p in payments if p.status == "captured"]
        if not target_pay or target_pay.status != "captured":
            errors.append("simulate_refund requires a verified captured target_payment_id")
        if len(captured_pays) < 2 and rec.diagnosis == DiagnosisCode.DUPLICATE_CAPTURE:
            errors.append("duplicate_capture requires at least 2 verified captured payments")
        if target_pay:
            if any(r.payment_id == target_pay.id for r in refunds):
                errors.append(f"Conflicting refund already exists for payment '{target_pay.id}'")
            if rec.refund_amount_paise is None or rec.refund_amount_paise != target_pay.amount_paise:
                errors.append(
                    f"Refund amount ({rec.refund_amount_paise}) must exactly match verified payment amount ({target_pay.amount_paise})"
                )
            if rec.currency != target_pay.currency:
                errors.append(f"Refund currency ({rec.currency}) must match payment currency ({target_pay.currency})")

    elif rec.recommended_action == ActionType.INFORM_CUSTOMER:
        if rec.diagnosis == DiagnosisCode.REFUND_IN_PROGRESS and not refunds:
            errors.append("refund_in_progress requires an existing verified refund record")

    elif rec.recommended_action == ActionType.REQUEST_INFORMATION:
        if not rec.missing_fields:
            errors.append("request_information must list missing_fields")

    elif rec.recommended_action == ActionType.ESCALATE:
        # Escalation is always safe as long as evidence & policy citations exist
        pass

    return RecommendationValidationResult(valid=len(errors) == 0, errors=errors)
