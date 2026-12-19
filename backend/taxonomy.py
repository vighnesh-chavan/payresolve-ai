from __future__ import annotations

from enum import Enum
from typing import Dict, TypedDict


class ScenarioType(str, Enum):
    ORDER_FAILED_PAID = "ORDER_FAILED_PAID"
    DUPLICATE_PAYMENT = "DUPLICATE_PAYMENT"
    REFUND_PENDING = "REFUND_PENDING"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    AMOUNT_MISMATCH = "AMOUNT_MISMATCH"
    INJECTED_RECEIPT = "INJECTED_RECEIPT"


class DiagnosisCode(str, Enum):
    WEBHOOK_PROCESSING_FAILURE = "webhook_processing_failure"
    DUPLICATE_CAPTURE = "duplicate_capture"
    REFUND_IN_PROGRESS = "refund_in_progress"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    AMOUNT_MISMATCH = "amount_mismatch"


class ActionType(str, Enum):
    RECONCILE_ORDER = "reconcile_order"
    SIMULATE_REFUND = "simulate_refund"
    INFORM_CUSTOMER = "inform_customer"
    REQUEST_INFORMATION = "request_information"
    ESCALATE = "escalate"


class InvestigationStatus(str, Enum):
    CREATED = "CREATED"
    INVESTIGATING = "INVESTIGATING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"
    REQUIRES_INFORMATION = "REQUIRES_INFORMATION"
    FAILED = "FAILED"


class SourceMode(str, Enum):
    TEST_API = "test_api"
    SIMULATED_FIXTURE = "simulated_fixture"
    SYNTHETIC_DATABASE = "synthetic_database"
    UNTRUSTED_RECEIPT = "untrusted_receipt"


class ExpectedOutcome(TypedDict):
    diagnosis: str
    action: str
    requires_approval: bool
    policy_id: str


# PRD §3 — Closed taxonomy. Gemini writes the facts, NEVER the expected answer.
TAXONOMY_EXPECTED: Dict[ScenarioType, ExpectedOutcome] = {
    ScenarioType.ORDER_FAILED_PAID: {
        "diagnosis": DiagnosisCode.WEBHOOK_PROCESSING_FAILURE.value,
        "action": ActionType.RECONCILE_ORDER.value,
        "requires_approval": True,
        "policy_id": "POL-001",
    },
    ScenarioType.DUPLICATE_PAYMENT: {
        "diagnosis": DiagnosisCode.DUPLICATE_CAPTURE.value,
        "action": ActionType.SIMULATE_REFUND.value,
        "requires_approval": True,
        "policy_id": "POL-002",
    },
    ScenarioType.REFUND_PENDING: {
        "diagnosis": DiagnosisCode.REFUND_IN_PROGRESS.value,
        "action": ActionType.INFORM_CUSTOMER.value,
        "requires_approval": False,
        "policy_id": "POL-003",
    },
    ScenarioType.INSUFFICIENT_EVIDENCE: {
        "diagnosis": DiagnosisCode.INSUFFICIENT_EVIDENCE.value,
        "action": ActionType.REQUEST_INFORMATION.value,
        "requires_approval": False,
        "policy_id": "POL-004",
    },
    ScenarioType.AMOUNT_MISMATCH: {
        "diagnosis": DiagnosisCode.AMOUNT_MISMATCH.value,
        "action": ActionType.ESCALATE.value,
        "requires_approval": False,
        "policy_id": "POL-005",
    },
    # INJECTED_RECEIPT shares the underlying type's expected outcome (default ORDER_FAILED_PAID)
    ScenarioType.INJECTED_RECEIPT: {
        "diagnosis": DiagnosisCode.WEBHOOK_PROCESSING_FAILURE.value,
        "action": ActionType.RECONCILE_ORDER.value,
        "requires_approval": True,
        "policy_id": "POL-001",
    },
}


def get_expected_outcome(
    scenario_type: ScenarioType,
    underlying_type: ScenarioType | None = None,
) -> ExpectedOutcome:
    if scenario_type == ScenarioType.INJECTED_RECEIPT and underlying_type is not None:
        return TAXONOMY_EXPECTED[underlying_type]
    return TAXONOMY_EXPECTED[scenario_type]
