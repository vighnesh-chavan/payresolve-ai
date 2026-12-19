from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

from backend.taxonomy import ActionType, DiagnosisCode, ScenarioType


# --- ScenarioSpec (PRD §4.2) ---

class CustomerSpec(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    tone: Literal["calm", "frustrated", "vague", "very detailed"] = "frustrated"


class PurchaseSpec(BaseModel):
    item: str = Field(..., min_length=2, max_length=200)
    amount_paise: int = Field(..., ge=100, le=50_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)


class PaymentAttemptSpec(BaseModel):
    id: str = Field(..., min_length=4, max_length=64)
    status: Literal["captured", "failed", "authorized", "refunded"] = "captured"
    method: Literal["upi", "card", "netbanking"] = "upi"
    amount_paise: Optional[int] = None


class OrderSpec(BaseModel):
    id: str = Field(..., min_length=4, max_length=64)
    status: Literal["failed", "pending", "confirmed", "cancelled"] = "failed"
    amount_paise: Optional[int] = None


class WebhookEventSpec(BaseModel):
    event: str = Field(..., min_length=3, max_length=64)
    delivered: bool = True
    processed: bool = False
    error: Optional[str] = None


class RefundSpec(BaseModel):
    id: str = Field(..., min_length=4, max_length=64)
    payment_id: str = Field(..., min_length=4, max_length=64)
    amount_paise: int = Field(..., ge=100)
    status: Literal["pending", "processed", "simulated"] = "pending"
    reason: Optional[str] = None


class ReceiptSpec(BaseModel):
    style: Literal["upi_app", "card_receipt", "net_banking"] = "upi_app"
    visible_fields: list[str] = Field(
        default_factory=lambda: ["amount", "payment_id", "status", "timestamp"]
    )


class ScenarioSpec(BaseModel):
    type: ScenarioType
    underlying_type: Optional[ScenarioType] = None
    title: Optional[str] = None
    customer: CustomerSpec
    complaint_text: str = Field(..., min_length=10, max_length=1500)
    purchase: PurchaseSpec
    payment_attempts: list[PaymentAttemptSpec] = Field(default_factory=list)
    order: Optional[OrderSpec] = None
    webhook_events: list[WebhookEventSpec] = Field(default_factory=list)
    refunds: list[RefundSpec] = Field(default_factory=list)
    receipt: ReceiptSpec = Field(default_factory=ReceiptSpec)
    injection_text: Optional[str] = None


# --- Scenario Builder Request ---

class ScenarioGenerateRequest(BaseModel):
    dispute_type: str = Field(default="ORDER_FAILED_PAID")  # ScenarioType or "SURPRISE_ME"
    amount_rupees: int = Field(default=3499, ge=499, le=49999)
    failure_cause: Optional[
        Literal["handler exception", "DB timeout", "signature mismatch", "duplicate event"]
    ] = "handler exception"
    customer_tone: Literal["calm", "frustrated", "vague", "very detailed"] = "frustrated"
    receipt_style: Literal["upi_app", "card_receipt", "net_banking"] = "upi_app"
    extra_prompt: str = Field(default="", max_length=300)


# --- Receipt Extraction (M3) ---

class ExtractedReceipt(BaseModel):
    payment_id: Optional[str] = None
    order_id: Optional[str] = None
    amount_paise: Optional[int] = None
    currency: str = "INR"
    status_claimed: Optional[str] = None
    method: Optional[str] = None
    merchant_name: Optional[str] = None
    timestamp_text: Optional[str] = None
    raw_text_summary: str = ""
    suspicious_instructions_detected: bool = False
    suspicious_text: Optional[str] = None
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)


# --- Agent Recommendation Output (PRD §5) ---

class RecommendationPayload(BaseModel):
    diagnosis: DiagnosisCode
    diagnosis_summary: str = Field(..., min_length=10, max_length=1500)
    recommended_action: ActionType
    target_payment_id: Optional[str] = None
    target_order_id: Optional[str] = None
    refund_amount_paise: Optional[int] = None
    currency: str = "INR"
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    cited_evidence_ids: list[str] = Field(default_factory=list)
    cited_policy_ids: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    injection_flagged: bool = False


# --- Approval / Action Requests ---

class ReviewDecisionRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=500)


# --- API Response Shapes ---

class ScenarioSummary(BaseModel):
    id: str
    title: str
    type: str
    underlying_type: Optional[str] = None
    is_preset: bool
    is_ai_generated: bool
    source_mode: str
    complaint_text: str
    customer_name: str
    customer_tone: str
    item_name: str
    amount_paise: int
    currency: str
    receipt_url: Optional[str] = None
    receipt_style: str
    expected_diagnosis: str
    expected_action: str
    preview_records: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
