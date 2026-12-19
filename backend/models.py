from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from backend.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(String(64), primary_key=True)
    title = Column(String(200), nullable=False)
    type = Column(String(64), nullable=False, index=True)
    underlying_type = Column(String(64), nullable=True)
    is_preset = Column(Boolean, default=False, nullable=False)
    is_ai_generated = Column(Boolean, default=False, nullable=False)
    source_mode = Column(String(32), default="simulated_fixture", nullable=False)

    # Stored spec & metadata
    spec_json = Column(JSON, nullable=False)
    complaint_text = Column(Text, nullable=False)
    customer_name = Column(String(120), nullable=False)
    customer_tone = Column(String(64), nullable=False)
    item_name = Column(String(200), nullable=False)
    amount_paise = Column(Integer, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    receipt_path = Column(String(512), nullable=True)
    receipt_style = Column(String(32), default="upi_app", nullable=False)
    injection_text = Column(Text, nullable=True)

    # Ground truth derived strictly from TAXONOMY_EXPECTED (never shown to agent)
    expected_diagnosis = Column(String(64), nullable=False)
    expected_action = Column(String(64), nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PaymentAttempt(Base):
    __tablename__ = "payment_attempts"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id = Column(String(64), nullable=True, index=True)
    customer_name = Column(String(120), nullable=True)
    amount_paise = Column(Integer, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    status = Column(String(32), nullable=False)  # captured, failed, authorized, refunded
    method = Column(String(32), nullable=False)  # upi, card, netbanking
    source_mode = Column(String(32), default="simulated_fixture", nullable=False)
    captured_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    raw_metadata = Column(JSON, nullable=True)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_name = Column(String(120), nullable=False)
    item_name = Column(String(200), nullable=False)
    amount_paise = Column(Integer, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    status = Column(String(32), nullable=False)  # failed, pending, confirmed, cancelled
    payment_id = Column(String(64), nullable=True)
    source_mode = Column(String(32), default="synthetic_database", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id = Column(String(64), nullable=True, index=True)
    order_id = Column(String(64), nullable=True, index=True)
    event_type = Column(String(64), nullable=False)
    delivered = Column(Boolean, default=True, nullable=False)
    processed = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)
    source_mode = Column(String(32), default="synthetic_database", nullable=False)
    received_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Refund(Base):
    __tablename__ = "refunds"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id = Column(String(64), nullable=False, index=True)
    amount_paise = Column(Integer, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    status = Column(String(32), nullable=False)  # pending, processed, simulated
    reason = Column(String(200), nullable=True)
    source_mode = Column(String(32), default="simulated_fixture", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ApplicationLog(Base):
    __tablename__ = "application_logs"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    service = Column(String(64), nullable=False)
    level = Column(String(16), nullable=False)
    message = Column(Text, nullable=False)
    payment_id = Column(String(64), nullable=True)
    order_id = Column(String(64), nullable=True)
    source_mode = Column(String(32), default="synthetic_database", nullable=False)
    logged_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(String(64), primary_key=True)
    scenario_id = Column(String(64), ForeignKey("scenarios.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(32), default="CREATED", nullable=False, index=True)

    complaint_text = Column(Text, nullable=False)
    customer_name = Column(String(120), nullable=True)
    provided_payment_id = Column(String(64), nullable=True)
    provided_order_id = Column(String(64), nullable=True)
    receipt_path = Column(String(512), nullable=True)
    extracted_receipt_json = Column(JSON, nullable=True)

    injection_detected = Column(Boolean, default=False, nullable=False)
    injection_notes = Column(Text, nullable=True)

    evidence_hash = Column(String(128), nullable=True)
    before_state_json = Column(JSON, nullable=True)
    after_state_json = Column(JSON, nullable=True)
    customer_message = Column(Text, nullable=True)

    duration_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(String(64), primary_key=True)  # e.g., EV-001
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_type = Column(String(64), nullable=False)  # receipt, payment, order, webhook, refund, app_log, policy
    source_mode = Column(String(32), nullable=False)
    verified = Column(Boolean, default=False, nullable=False)
    summary = Column(Text, nullable=False)
    payload_json = Column(JSON, nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
    step_index = Column(Integer, nullable=False)
    agent_name = Column(String(64), default="PayResolveAgent", nullable=False)
    tool_name = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False)  # running, success, error, blocked
    duration_ms = Column(Integer, default=0, nullable=False)
    input_json = Column(JSON, nullable=True)
    output_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(String(64), primary_key=True)
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    diagnosis = Column(String(64), nullable=False)
    diagnosis_summary = Column(Text, nullable=False)
    recommended_action = Column(String(64), nullable=False)
    target_payment_id = Column(String(64), nullable=True)
    target_order_id = Column(String(64), nullable=True)
    refund_amount_paise = Column(Integer, nullable=True)
    currency = Column(String(8), default="INR", nullable=False)
    confidence = Column(Float, default=0.9, nullable=False)
    cited_evidence_ids = Column(JSON, nullable=False, default=list)
    cited_policy_ids = Column(JSON, nullable=False, default=list)
    missing_fields = Column(JSON, nullable=False, default=list)
    injection_flagged = Column(Boolean, default=False, nullable=False)
    validator_passed = Column(Boolean, default=False, nullable=False)
    validator_errors = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(String(64), primary_key=True)
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
    decision = Column(String(32), nullable=False)  # approve, reject, escalate
    reviewer = Column(String(120), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Action(Base):
    __tablename__ = "actions"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_actions_idempotency_key"),)

    id = Column(String(64), primary_key=True)
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
    idempotency_key = Column(String(200), nullable=False, unique=True, index=True)
    action_type = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False)  # executed, verified, failed
    request_payload = Column(JSON, nullable=False)
    result_payload = Column(JSON, nullable=False)
    verified = Column(Boolean, default=False, nullable=False)
    executed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
    actor = Column(String(120), nullable=False)
    event = Column(String(100), nullable=False)
    details_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DecisionAssessment(Base):
    __tablename__ = "decision_assessments"

    id = Column(String(64), primary_key=True)
    investigation_id = Column(
        String(64),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    model_name = Column(String(64), nullable=False)
    mode = Column(String(32), nullable=False)  # gemini_decision_2 or offline_fallback
    injection_probability = Column(Float, nullable=False)
    evidence_support_probability = Column(Float, nullable=False)
    calibrated_diagnosis = Column(String(64), nullable=False)
    calibrated_diagnosis_confidence = Column(Float, nullable=False)
    diagnosis_probabilities_json = Column(JSON, nullable=False)
    financial_risk_score = Column(Float, nullable=False)
    agrees_with_agent = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
