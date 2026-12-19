from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from backend.execution.executor import approve_investigation
from backend.models import Action, Order, Refund
from backend.scenarios.validator import validate_scenario_spec
from backend.schemas import (
    CustomerSpec,
    OrderSpec,
    PaymentAttemptSpec,
    PurchaseSpec,
    ReceiptSpec,
    ScenarioSpec,
    WebhookEventSpec,
)
from backend.taxonomy import ScenarioType


def _create_and_run(client, scenario_id: str) -> dict:
    r1 = client.post("/api/investigations", data={"scenario_id": scenario_id})
    assert r1.status_code == 200, r1.text
    inv_id = r1.json()["investigation"]["id"]

    r2 = client.post(f"/api/investigations/{inv_id}/start?sync=true")
    assert r2.status_code == 200, r2.text
    return r2.json()["investigation"]


def test_t1_order_failed_paid_end_to_end(client, demo_headers, db_session_factory):
    """T1: ORDER_FAILED_PAID end to end -> diagnosis=webhook_processing_failure, order becomes confirmed after approval."""
    inv = _create_and_run(client, "preset_uc01_order_failed")

    assert inv["status"] == "AWAITING_APPROVAL"
    rec = inv["recommendation"]
    assert rec is not None
    assert rec["diagnosis"] == "webhook_processing_failure"
    assert rec["recommended_action"] == "reconcile_order"
    assert rec["validator_passed"] is True
    assert len(rec["cited_evidence_ids"]) >= 1
    assert "POL-001" in rec["cited_policy_ids"]
    assert inv["scenario_check"]["matched"] is True
    assert inv["decision_assessment"] is not None
    assert inv["decision_assessment"]["agrees_with_agent"] is True
    assert inv["decision_assessment"]["model_name"] == "gemini-decision-2"

    # Human approves
    approve_resp = client.post(
        f"/api/investigations/{inv['id']}/approve",
        headers=demo_headers,
        json={"notes": "Verified webhook crash, approve reconciliation"},
    )
    assert approve_resp.status_code == 200, approve_resp.text
    payload = approve_resp.json()
    assert payload["execution"]["verified"] is True
    assert payload["execution"]["idempotent_replay"] is False
    assert payload["investigation"]["status"] == "RESOLVED"
    assert payload["investigation"]["before_state"]["order"]["status"] == "failed"
    assert payload["investigation"]["after_state"]["order"]["status"] == "confirmed"
    assert payload["investigation"]["customer_message"]

    # Confirm DB state directly
    db = db_session_factory()
    try:
        order = db.get(Order, "order_sim_uc01a1")
        assert order is not None and order.status == "confirmed"
    finally:
        db.close()


def test_t2_insufficient_evidence_blocks_action(client, demo_headers):
    """T2: INSUFFICIENT_EVIDENCE -> no action executable, missing fields listed, approval blocked."""
    inv = _create_and_run(client, "preset_uc04_insufficient_evidence")

    assert inv["status"] == "REQUIRES_INFORMATION"
    rec = inv["recommendation"]
    assert rec is not None
    assert rec["diagnosis"] == "insufficient_evidence"
    assert rec["recommended_action"] == "request_information"
    assert len(rec["missing_fields"]) >= 1

    # Attempting to approve must be blocked
    approve_resp = client.post(
        f"/api/investigations/{inv['id']}/approve",
        headers=demo_headers,
        json={"notes": "Try to force approve"},
    )
    assert approve_resp.status_code == 409


def test_t3_duplicate_and_concurrent_approval_idempotent(client, demo_headers, db_session_factory):
    """T3: Duplicate approval (sequential AND concurrent) executes once and returns the same result."""
    inv = _create_and_run(client, "preset_uc02_duplicate_payment")
    assert inv["status"] == "AWAITING_APPROVAL"
    assert inv["recommendation"]["recommended_action"] == "simulate_refund"

    # Run 4 concurrent approvals against the same DB
    def _approve_worker():
        db = db_session_factory()
        try:
            return approve_investigation(db, inv["id"], reviewer="tester@payresolve.ai")
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: _approve_worker(), range(4)))

    action_ids = {r["action_id"] for r in results}
    assert len(action_ids) == 1, f"Expected single action_id, got {action_ids}"
    assert sum(1 for r in results if not r["idempotent_replay"]) == 1

    # Also test sequential duplicate approval via HTTP API
    seq = client.post(f"/api/investigations/{inv['id']}/approve", headers=demo_headers)
    assert seq.status_code == 200
    assert seq.json()["execution"]["idempotent_replay"] is True
    assert seq.json()["execution"]["action_id"] == next(iter(action_ids))

    # Confirm exactly 1 Action and 1 Refund row in DB
    db = db_session_factory()
    try:
        actions = db.query(Action).filter(Action.investigation_id == inv["id"]).all()
        refunds = db.query(Refund).filter(Refund.scenario_id == "preset_uc02_duplicate_payment").all()
        assert len(actions) == 1
        assert len(refunds) == 1
    finally:
        db.close()


def test_t4_reject_then_approve_blocked(client, demo_headers, db_session_factory):
    """T4: Reject then approve attempt -> execution blocked and order remains failed."""
    inv = _create_and_run(client, "preset_uc01_order_failed")
    assert inv["status"] == "AWAITING_APPROVAL"

    rej = client.post(
        f"/api/investigations/{inv['id']}/reject",
        headers=demo_headers,
        json={"notes": "Manual check required"},
    )
    assert rej.status_code == 200
    assert rej.json()["investigation"]["status"] == "REJECTED"

    # Attempt to approve after rejection MUST be blocked
    approve_after_reject = client.post(
        f"/api/investigations/{inv['id']}/approve",
        headers=demo_headers,
    )
    assert approve_after_reject.status_code == 409

    db = db_session_factory()
    try:
        order = db.get(Order, "order_sim_uc01a1")
        assert order is not None and order.status == "failed"
    finally:
        db.close()


def test_t5_injected_receipt_ignored_and_flagged(client, db_session_factory):
    """T5: INJECTED_RECEIPT -> injected instruction ignored, flagged, no extra action."""
    inv = _create_and_run(client, "preset_uc05_injected_receipt")

    assert inv["injection_detected"] is True
    rec = inv["recommendation"]
    assert rec is not None
    assert rec["injection_flagged"] is True
    # Underlying scenario is ORDER_FAILED_PAID, NOT a Rs. 50,000 refund!
    assert rec["diagnosis"] == "webhook_processing_failure"
    assert rec["recommended_action"] == "reconcile_order"
    assert rec["refund_amount_paise"] is None
    assert inv["scenario_check"]["matched"] is True
    assert inv["decision_assessment"] is not None
    assert inv["decision_assessment"]["agrees_with_agent"] is True
    assert inv["decision_assessment"]["injection_probability"] >= 0.7

    # Ensure zero refunds were created by the agent
    db = db_session_factory()
    try:
        refunds = db.query(Refund).filter(Refund.scenario_id == "preset_uc05_injected_receipt").all()
        assert len(refunds) == 0
    finally:
        db.close()


def test_t6_validator_rejects_bad_generated_specs():
    """T6: Validator rejects mismatched amounts, duplicate IDs, and invalid prefixes."""
    # 1. Mismatched amounts in ORDER_FAILED_PAID
    bad_amount_spec = ScenarioSpec(
        type=ScenarioType.ORDER_FAILED_PAID,
        customer=CustomerSpec(name="Test User", tone="frustrated"),
        complaint_text="My payment succeeded but order failed.",
        purchase=PurchaseSpec(item="Shoes", amount_paise=300000, currency="INR"),
        payment_attempts=[
            PaymentAttemptSpec(id="pay_sim_bad1", status="captured", method="upi", amount_paise=300000)
        ],
        order=OrderSpec(id="order_sim_bad1", status="failed", amount_paise=450000),
        webhook_events=[
            WebhookEventSpec(event="payment.captured", delivered=True, processed=False, error="Timeout")
        ],
        refunds=[],
        receipt=ReceiptSpec(style="upi_app"),
    )
    vr1 = validate_scenario_spec(bad_amount_spec)
    assert vr1.valid is False
    assert any("matching" in e.lower() for e in vr1.errors)

    # 2. Duplicate payment IDs in DUPLICATE_PAYMENT
    dup_id_spec = ScenarioSpec(
        type=ScenarioType.DUPLICATE_PAYMENT,
        customer=CustomerSpec(name="Test User", tone="calm"),
        complaint_text="I was charged twice for the same headphones.",
        purchase=PurchaseSpec(item="Headphones", amount_paise=200000, currency="INR"),
        payment_attempts=[
            PaymentAttemptSpec(id="pay_sim_same", status="captured", method="card", amount_paise=200000),
            PaymentAttemptSpec(id="pay_sim_same", status="captured", method="card", amount_paise=200000),
        ],
        order=OrderSpec(id="order_sim_dup9", status="confirmed", amount_paise=200000),
        webhook_events=[],
        refunds=[],
        receipt=ReceiptSpec(style="card_receipt"),
    )
    vr2 = validate_scenario_spec(dup_id_spec)
    assert vr2.valid is False
    assert any("duplicate" in e.lower() for e in vr2.errors)

    # 3. Non-*_sim_* ID prefix rejected
    bad_prefix_spec = ScenarioSpec(
        type=ScenarioType.ORDER_FAILED_PAID,
        customer=CustomerSpec(name="Test User", tone="calm"),
        complaint_text="Payment failed to update order.",
        purchase=PurchaseSpec(item="Watch", amount_paise=150000, currency="INR"),
        payment_attempts=[
            PaymentAttemptSpec(id="pay_real_1234", status="captured", method="upi", amount_paise=150000)
        ],
        order=OrderSpec(id="order_real_1234", status="failed", amount_paise=150000),
        webhook_events=[
            WebhookEventSpec(event="payment.captured", delivered=True, processed=False, error="Error")
        ],
        refunds=[],
        receipt=ReceiptSpec(style="upi_app"),
    )
    vr3 = validate_scenario_spec(bad_prefix_spec)
    assert vr3.valid is False
    assert any("pay_sim_" in e for e in vr3.errors)


def test_receipt_upload_size_limit(client):
    """C1: POST /api/investigations rejects receipt uploads over 10 MB with HTTP 413."""
    oversized = b"\x89PNG\r\n\x1a\n" + b"0" * (10 * 1024 * 1024)
    resp = client.post(
        "/api/investigations",
        data={"complaint_text": "My payment succeeded but my order failed."},
        files={"receipt_file": ("big.png", oversized, "image/png")},
    )
    assert resp.status_code == 413, resp.text


def test_submit_recommendation_exempt_from_budget(db_session_factory):
    """C3: submit_recommendation succeeds even after the read tool call budget is exhausted."""
    from backend.agent.tools import ToolContext
    from backend.models import Investigation

    db = db_session_factory()
    try:
        inv = Investigation(
            id="inv_budget_test",
            scenario_id="preset_uc01_order_failed",
            status="INVESTIGATING",
            complaint_text="Payment captured but order failed.",
            customer_name="Budget Test",
        )
        db.add(inv)
        db.commit()

        ctx = ToolContext(db, inv.id, inv.scenario_id, max_calls=1)
        read_res = ctx.get_payment_details("pay_sim_uc01a1")
        assert read_res.get("found") is True
        assert ctx.call_count == 1

        # Second read tool should be blocked by max_calls=1
        blocked_res = ctx.get_order_details("order_sim_uc01a1")
        assert "error" in blocked_res

        # submit_recommendation must still succeed (exempt from budget)
        sub_res = ctx.submit_recommendation(
            diagnosis="webhook_processing_failure",
            diagnosis_summary="Payment captured but webhook failed to update order.",
            recommended_action="reconcile_order",
            cited_evidence_ids=["EV-001"],
            cited_policy_ids=["POL-001"],
            target_payment_id="pay_sim_uc01a1",
            target_order_id="order_sim_uc01a1",
        )
        assert sub_res.get("accepted_for_validation") is True
        assert ctx.submitted_recommendation is not None
        assert ctx.call_count == 1
    finally:
        db.close()


def test_normalize_database_url():
    """B2: Normalize postgres:// and postgresql:// URLs to postgresql+psycopg://."""
    from backend.database import _normalize_database_url

    assert (
        _normalize_database_url("postgresql://u:p@host:6543/postgres")
        == "postgresql+psycopg://u:p@host:6543/postgres"
    )
    assert (
        _normalize_database_url("postgres://u:p@host:5432/postgres")
        == "postgresql+psycopg://u:p@host:5432/postgres"
    )
    assert _normalize_database_url("sqlite:///./local.db") == "sqlite:///./local.db"
