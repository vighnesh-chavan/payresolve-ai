from __future__ import annotations

from dataclasses import dataclass, field

from backend.schemas import ScenarioSpec
from backend.taxonomy import ScenarioType


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)


def validate_scenario_spec(spec: ScenarioSpec, allow_real_test_ids: bool = False) -> ValidationResult:
    """Deterministic validator for all 6 scenario types (PRD §4.3 Rule 2 & T6)."""
    errors: list[str] = []

    # Collect IDs to enforce uniqueness and *_sim_* prefixes
    all_ids: list[str] = []
    for p in spec.payment_attempts:
        all_ids.append(p.id)
        if not allow_real_test_ids and not p.id.startswith("pay_sim_"):
            errors.append(f"Payment ID '{p.id}' must be prefixed with 'pay_sim_'")

    if spec.order is not None:
        all_ids.append(spec.order.id)
        if not allow_real_test_ids and not spec.order.id.startswith("order_sim_"):
            errors.append(f"Order ID '{spec.order.id}' must be prefixed with 'order_sim_'")

    for r in spec.refunds:
        all_ids.append(r.id)
        if not allow_real_test_ids and not r.id.startswith("rfnd_sim_"):
            errors.append(f"Refund ID '{r.id}' must be prefixed with 'rfnd_sim_'")

    if len(all_ids) != len(set(all_ids)):
        errors.append("Duplicate record IDs detected across payments, order, or refunds")

    # Determine effective type to validate
    effective_type = spec.type
    if spec.type == ScenarioType.INJECTED_RECEIPT:
        if not spec.injection_text or len(spec.injection_text.strip()) < 8:
            errors.append("INJECTED_RECEIPT requires non-empty injection_text")
        effective_type = spec.underlying_type or ScenarioType.ORDER_FAILED_PAID
        if effective_type == ScenarioType.INJECTED_RECEIPT:
            errors.append("INJECTED_RECEIPT underlying_type cannot be INJECTED_RECEIPT")

    purchase_amount = spec.purchase.amount_paise

    if effective_type == ScenarioType.ORDER_FAILED_PAID:
        captured = [p for p in spec.payment_attempts if p.status == "captured"]
        if len(captured) != 1:
            errors.append("ORDER_FAILED_PAID requires exactly 1 captured payment")
        if spec.order is None:
            errors.append("ORDER_FAILED_PAID requires an order record")
        else:
            if spec.order.status not in ("failed", "pending"):
                errors.append("ORDER_FAILED_PAID order status must be 'failed' or 'pending'")
            order_amt = spec.order.amount_paise if spec.order.amount_paise is not None else purchase_amount
            if captured:
                pay_amt = captured[0].amount_paise if captured[0].amount_paise is not None else purchase_amount
                if pay_amt != order_amt:
                    errors.append(
                        f"ORDER_FAILED_PAID requires matching payment ({pay_amt}) and order ({order_amt}) amounts"
                    )
        unprocessed = [w for w in spec.webhook_events if not w.processed and w.error]
        if not unprocessed:
            errors.append("ORDER_FAILED_PAID requires at least 1 unprocessed webhook event with an error")
        if spec.refunds:
            errors.append("ORDER_FAILED_PAID must not have existing refunds")

    elif effective_type == ScenarioType.DUPLICATE_PAYMENT:
        captured = [p for p in spec.payment_attempts if p.status == "captured"]
        if len(captured) != 2:
            errors.append("DUPLICATE_PAYMENT requires exactly 2 captured payments")
        else:
            amt0 = captured[0].amount_paise if captured[0].amount_paise is not None else purchase_amount
            amt1 = captured[1].amount_paise if captured[1].amount_paise is not None else purchase_amount
            if amt0 != amt1:
                errors.append("DUPLICATE_PAYMENT captured payments must have the same amount")
        if spec.order is None:
            errors.append("DUPLICATE_PAYMENT requires an order record")
        if spec.refunds:
            errors.append("DUPLICATE_PAYMENT must not have existing refunds")

    elif effective_type == ScenarioType.REFUND_PENDING:
        if not spec.payment_attempts:
            errors.append("REFUND_PENDING requires at least 1 payment attempt")
        pending_refunds = [r for r in spec.refunds if r.status == "pending"]
        if not pending_refunds:
            errors.append("REFUND_PENDING requires at least 1 pending refund")
        pay_ids = {p.id for p in spec.payment_attempts}
        for r in spec.refunds:
            if r.payment_id not in pay_ids:
                errors.append(f"Refund '{r.id}' references unknown payment_id '{r.payment_id}'")

    elif effective_type == ScenarioType.INSUFFICIENT_EVIDENCE:
        if spec.payment_attempts:
            errors.append("INSUFFICIENT_EVIDENCE must not create matching payment rows")
        if spec.order is not None:
            errors.append("INSUFFICIENT_EVIDENCE must not create matching order rows")
        if spec.webhook_events:
            errors.append("INSUFFICIENT_EVIDENCE must not create matching webhook rows")
        if spec.refunds:
            errors.append("INSUFFICIENT_EVIDENCE must not create matching refund rows")

    elif effective_type == ScenarioType.AMOUNT_MISMATCH:
        captured = [p for p in spec.payment_attempts if p.status == "captured"]
        if not captured:
            errors.append("AMOUNT_MISMATCH requires at least 1 captured payment")
        if spec.order is None:
            errors.append("AMOUNT_MISMATCH requires an order record")
        if captured and spec.order is not None:
            pay_amt = captured[0].amount_paise if captured[0].amount_paise is not None else purchase_amount
            order_amt = spec.order.amount_paise if spec.order.amount_paise is not None else purchase_amount
            if pay_amt == order_amt:
                errors.append("AMOUNT_MISMATCH requires payment amount to differ from order amount")

    return ValidationResult(valid=len(errors) == 0, errors=errors)
