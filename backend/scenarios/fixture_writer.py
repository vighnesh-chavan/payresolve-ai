from __future__ import annotations

import uuid
from sqlalchemy.orm import Session

from backend.models import (
    ApplicationLog,
    Order,
    PaymentAttempt,
    Refund,
    Scenario,
    WebhookEvent,
)
from backend.scenarios.receipt_renderer import render_receipt_png
from backend.schemas import ScenarioSpec
from backend.taxonomy import ScenarioType, get_expected_outcome


def write_scenario_fixtures(
    db: Session,
    spec: ScenarioSpec,
    *,
    scenario_id: str | None = None,
    is_preset: bool = False,
    is_ai_generated: bool = False,
    source_mode: str = "simulated_fixture",
) -> Scenario:
    """Writes a validated ScenarioSpec and all its scenario-scoped fixture records to DB,
    and renders its deterministic PNG receipt.
    """
    sid = scenario_id or f"scn_{uuid.uuid4().hex[:10]}"
    expected = get_expected_outcome(spec.type, spec.underlying_type)
    title = spec.title or f"{spec.type.value.replace('_', ' ').title()} — {spec.purchase.item}"

    receipt_path = render_receipt_png(spec, sid)

    scenario = Scenario(
        id=sid,
        title=title[:200],
        type=spec.type.value,
        underlying_type=spec.underlying_type.value if spec.underlying_type else None,
        is_preset=is_preset,
        is_ai_generated=is_ai_generated,
        source_mode=source_mode,
        spec_json=spec.model_dump(mode="json"),
        complaint_text=spec.complaint_text,
        customer_name=spec.customer.name,
        customer_tone=spec.customer.tone,
        item_name=spec.purchase.item,
        amount_paise=spec.purchase.amount_paise,
        currency=spec.purchase.currency,
        receipt_path=str(receipt_path),
        receipt_style=spec.receipt.style,
        injection_text=spec.injection_text,
        expected_diagnosis=expected["diagnosis"],
        expected_action=expected["action"],
    )
    db.add(scenario)
    db.flush()

    order_id = spec.order.id if spec.order else None

    # Payments
    for idx, p in enumerate(spec.payment_attempts):
        pay_amount = p.amount_paise if p.amount_paise is not None else spec.purchase.amount_paise
        db.add(
            PaymentAttempt(
                id=p.id,
                scenario_id=sid,
                order_id=order_id,
                customer_name=spec.customer.name,
                amount_paise=pay_amount,
                currency=spec.purchase.currency,
                status=p.status,
                method=p.method,
                source_mode=source_mode,
                raw_metadata={"attempt_index": idx + 1, "item": spec.purchase.item},
            )
        )

    # Order
    if spec.order is not None:
        order_amount = (
            spec.order.amount_paise
            if spec.order.amount_paise is not None
            else spec.purchase.amount_paise
        )
        linked_payment = spec.payment_attempts[0].id if spec.payment_attempts else None
        db.add(
            Order(
                id=spec.order.id,
                scenario_id=sid,
                customer_name=spec.customer.name,
                item_name=spec.purchase.item,
                amount_paise=order_amount,
                currency=spec.purchase.currency,
                status=spec.order.status,
                payment_id=linked_payment,
                source_mode="synthetic_database",
            )
        )

    # Webhooks + synthetic app logs
    primary_pay_id = spec.payment_attempts[0].id if spec.payment_attempts else None
    for idx, w in enumerate(spec.webhook_events):
        wh_id = f"wh_{sid}_{idx + 1}"
        db.add(
            WebhookEvent(
                id=wh_id,
                scenario_id=sid,
                payment_id=primary_pay_id,
                order_id=order_id,
                event_type=w.event,
                delivered=w.delivered,
                processed=w.processed,
                error_message=w.error,
                source_mode="synthetic_database",
            )
        )
        if not w.processed and w.error:
            db.add(
                ApplicationLog(
                    id=f"log_{sid}_{idx + 1}",
                    scenario_id=sid,
                    service="order-webhook-consumer",
                    level="ERROR",
                    message=f"Failed handling {w.event} for order={order_id} payment={primary_pay_id}: {w.error}",
                    payment_id=primary_pay_id,
                    order_id=order_id,
                    source_mode="synthetic_database",
                )
            )

    # Refunds
    for r in spec.refunds:
        db.add(
            Refund(
                id=r.id,
                scenario_id=sid,
                payment_id=r.payment_id,
                amount_paise=r.amount_paise,
                currency=spec.purchase.currency,
                status=r.status,
                reason=r.reason or "Customer dispute refund",
                source_mode="simulated_fixture",
            )
        )

    db.commit()
    db.refresh(scenario)
    return scenario
