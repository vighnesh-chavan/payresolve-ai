from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Callable

import httpx
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models import (
    AgentExecution,
    ApplicationLog,
    Evidence,
    Order,
    PaymentAttempt,
    Refund,
    WebhookEvent,
)
from backend.policies.rag import policy_rag
from backend.schemas import RecommendationPayload
from backend.taxonomy import ActionType, DiagnosisCode


class ToolBudgetExceeded(RuntimeError):
    pass


class ToolContext:
    """Scenario-scoped read-only tool runtime with strict call budget, evidence recording,
    and timeline persistence (PRD §5).
    """

    def __init__(
        self,
        db: Session,
        investigation_id: str,
        scenario_id: str | None,
        *,
        max_calls: int | None = None,
    ) -> None:
        self.db = db
        self.investigation_id = investigation_id
        self.scenario_id = scenario_id
        self.max_calls = max_calls or settings.max_tool_calls
        self.call_count = 0
        self.step_index = 0
        self.evidence_counter = 0
        self.evidence_ids: list[str] = []
        self.verified_evidence_payloads: list[dict[str, Any]] = []
        self.submitted_recommendation: RecommendationPayload | None = None

    def record_evidence(
        self,
        *,
        evidence_type: str,
        source_mode: str,
        verified: bool,
        summary: str,
        payload: dict[str, Any],
    ) -> str:
        self.evidence_counter += 1
        ev_id = f"EV-{self.evidence_counter:03d}"
        ev = Evidence(
            id=f"{self.investigation_id}:{ev_id}",
            investigation_id=self.investigation_id,
            evidence_type=evidence_type,
            source_mode=source_mode,
            verified=verified,
            summary=summary,
            payload_json=payload,
        )
        self.db.add(ev)
        self.db.commit()
        self.evidence_ids.append(ev_id)
        if verified:
            self.verified_evidence_payloads.append(
                {
                    "id": ev_id,
                    "type": evidence_type,
                    "source_mode": source_mode,
                    "payload": payload,
                }
            )
        return ev_id

    def compute_evidence_hash(self) -> str:
        canonical = json.dumps(self.verified_evidence_payloads, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _run_tool(
        self,
        tool_name: str,
        inputs: dict[str, Any],
        fn: Callable[[], dict[str, Any]],
        *,
        count_toward_budget: bool = True,
    ) -> dict[str, Any]:
        if count_toward_budget and self.call_count >= self.max_calls:
            self.step_index += 1
            self.db.add(
                AgentExecution(
                    investigation_id=self.investigation_id,
                    step_index=self.step_index,
                    agent_name="PayResolveAgent",
                    tool_name=tool_name,
                    status="blocked",
                    duration_ms=0,
                    input_json=inputs,
                    output_json={"error": f"Tool call limit ({self.max_calls}) reached"},
                )
            )
            self.db.commit()
            return {"error": f"Tool call limit ({self.max_calls}) reached. Submit recommendation now."}

        if count_toward_budget:
            self.call_count += 1
        self.step_index += 1
        t0 = time.perf_counter()
        try:
            result = fn()
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            self.db.add(
                AgentExecution(
                    investigation_id=self.investigation_id,
                    step_index=self.step_index,
                    agent_name="PayResolveAgent",
                    tool_name=tool_name,
                    status="success",
                    duration_ms=elapsed_ms,
                    input_json=inputs,
                    output_json=result,
                )
            )
            self.db.commit()
            return result
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            err_payload = {"error": str(exc)}
            self.db.add(
                AgentExecution(
                    investigation_id=self.investigation_id,
                    step_index=self.step_index,
                    agent_name="PayResolveAgent",
                    tool_name=tool_name,
                    status="error",
                    duration_ms=elapsed_ms,
                    input_json=inputs,
                    output_json=err_payload,
                )
            )
            self.db.commit()
            return err_payload

    # --- Tool implementations (all read-only and scenario-scoped) ---

    def get_payment_details(self, payment_id: str) -> dict[str, Any]:
        """Look up verified payment details by payment_id (Razorpay test API for real pay_ IDs, else scenario fixture)."""

        def _impl() -> dict[str, Any]:
            # Real Razorpay test-mode lookup for non-simulated pay_ IDs when keys are configured
            if (
                payment_id.startswith("pay_")
                and not payment_id.startswith("pay_sim_")
                and settings.razorpay_key_id
                and settings.razorpay_key_secret
            ):
                with httpx.Client(timeout=settings.per_call_timeout_seconds) as client:
                    resp = client.get(
                        f"https://api.razorpay.com/v1/payments/{payment_id}",
                        auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    payload = {
                        "id": data.get("id"),
                        "order_id": data.get("order_id"),
                        "amount_paise": data.get("amount"),
                        "currency": data.get("currency", "INR"),
                        "status": data.get("status"),
                        "method": data.get("method"),
                    }
                    ev_id = self.record_evidence(
                        evidence_type="payment",
                        source_mode="test_api",
                        verified=True,
                        summary=f"Razorpay test API payment {payload['id']} status={payload['status']} amount={payload['amount_paise']}",
                        payload=payload,
                    )
                    return {"found": True, "evidence_id": ev_id, "source_mode": "test_api", "payment": payload}

            q = self.db.query(PaymentAttempt).filter(PaymentAttempt.id == payment_id)
            if self.scenario_id:
                q = q.filter(PaymentAttempt.scenario_id == self.scenario_id)
            row = q.first()
            if not row:
                return {"found": False, "payment_id": payment_id, "message": "No matching payment found in scenario"}

            payload = {
                "id": row.id,
                "order_id": row.order_id,
                "customer_name": row.customer_name,
                "amount_paise": row.amount_paise,
                "currency": row.currency,
                "status": row.status,
                "method": row.method,
            }
            ev_id = self.record_evidence(
                evidence_type="payment",
                source_mode=row.source_mode,
                verified=True,
                summary=f"Payment {row.id}: status={row.status}, amount={row.amount_paise} {row.currency}, method={row.method}",
                payload=payload,
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": row.source_mode, "payment": payload}

        return self._run_tool("get_payment_details", {"payment_id": payment_id}, _impl)

    def get_order_details(self, order_id: str) -> dict[str, Any]:
        """Look up order status, amount, and linked payment by order_id."""

        def _impl() -> dict[str, Any]:
            q = self.db.query(Order).filter(Order.id == order_id)
            if self.scenario_id:
                q = q.filter(Order.scenario_id == self.scenario_id)
            row = q.first()
            if not row:
                return {"found": False, "order_id": order_id, "message": "No matching order found in scenario"}

            payload = {
                "id": row.id,
                "customer_name": row.customer_name,
                "item_name": row.item_name,
                "amount_paise": row.amount_paise,
                "currency": row.currency,
                "status": row.status,
                "payment_id": row.payment_id,
            }
            ev_id = self.record_evidence(
                evidence_type="order",
                source_mode=row.source_mode,
                verified=True,
                summary=f"Order {row.id}: status={row.status}, amount={row.amount_paise} {row.currency}, item={row.item_name}",
                payload=payload,
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": row.source_mode, "order": payload}

        return self._run_tool("get_order_details", {"order_id": order_id}, _impl)

    def get_webhook_logs(self, payment_id: str = "", order_id: str = "") -> dict[str, Any]:
        """Retrieve webhook delivery and processing logs for this scenario."""

        def _impl() -> dict[str, Any]:
            q = self.db.query(WebhookEvent)
            if self.scenario_id:
                q = q.filter(WebhookEvent.scenario_id == self.scenario_id)
            if payment_id:
                q = q.filter(WebhookEvent.payment_id == payment_id)
            if order_id:
                q = q.filter(WebhookEvent.order_id == order_id)
            rows = q.all()
            if not rows:
                return {"found": False, "webhooks": [], "message": "No webhook logs found"}

            items = [
                {
                    "id": r.id,
                    "event_type": r.event_type,
                    "payment_id": r.payment_id,
                    "order_id": r.order_id,
                    "delivered": r.delivered,
                    "processed": r.processed,
                    "error_message": r.error_message,
                }
                for r in rows
            ]
            ev_id = self.record_evidence(
                evidence_type="webhook",
                source_mode="synthetic_database",
                verified=True,
                summary=f"{len(items)} webhook log(s): " + "; ".join(
                    f"{i['event_type']} processed={i['processed']} err={i['error_message']}" for i in items
                ),
                payload={"webhooks": items},
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": "synthetic_database", "webhooks": items}

        return self._run_tool("get_webhook_logs", {"payment_id": payment_id, "order_id": order_id}, _impl)

    def get_refund_history(self, payment_id: str = "") -> dict[str, Any]:
        """Retrieve existing refund records for a payment or scenario."""

        def _impl() -> dict[str, Any]:
            q = self.db.query(Refund)
            if self.scenario_id:
                q = q.filter(Refund.scenario_id == self.scenario_id)
            if payment_id:
                q = q.filter(Refund.payment_id == payment_id)
            rows = q.all()
            if not rows:
                return {"found": False, "refunds": [], "message": "No refund records found"}

            items = [
                {
                    "id": r.id,
                    "payment_id": r.payment_id,
                    "amount_paise": r.amount_paise,
                    "currency": r.currency,
                    "status": r.status,
                    "reason": r.reason,
                }
                for r in rows
            ]
            ev_id = self.record_evidence(
                evidence_type="refund",
                source_mode="simulated_fixture",
                verified=True,
                summary=f"{len(items)} refund(s): " + "; ".join(
                    f"{i['id']} status={i['status']} amount={i['amount_paise']}" for i in items
                ),
                payload={"refunds": items},
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": "simulated_fixture", "refunds": items}

        return self._run_tool("get_refund_history", {"payment_id": payment_id}, _impl)

    def find_related_payments(self, order_id: str = "", customer_name: str = "") -> dict[str, Any]:
        """Find all payment attempts associated with an order or customer in this scenario."""

        def _impl() -> dict[str, Any]:
            q = self.db.query(PaymentAttempt)
            if self.scenario_id:
                q = q.filter(PaymentAttempt.scenario_id == self.scenario_id)
            if order_id:
                q = q.filter(PaymentAttempt.order_id == order_id)
            elif customer_name:
                q = q.filter(PaymentAttempt.customer_name == customer_name)
            rows = q.all()
            if not rows:
                return {"found": False, "payments": [], "message": "No related payments found"}

            items = [
                {
                    "id": r.id,
                    "order_id": r.order_id,
                    "amount_paise": r.amount_paise,
                    "currency": r.currency,
                    "status": r.status,
                    "method": r.method,
                }
                for r in rows
            ]
            ev_id = self.record_evidence(
                evidence_type="related_payments",
                source_mode=rows[0].source_mode,
                verified=True,
                summary=f"Found {len(items)} payment attempt(s): " + ", ".join(
                    f"{i['id']}({i['status']})" for i in items
                ),
                payload={"payments": items},
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": rows[0].source_mode, "payments": items}

        return self._run_tool(
            "find_related_payments",
            {"order_id": order_id, "customer_name": customer_name},
            _impl,
        )

    def get_application_logs(self, payment_id: str = "", order_id: str = "") -> dict[str, Any]:
        """Retrieve application service error logs for this scenario."""

        def _impl() -> dict[str, Any]:
            q = self.db.query(ApplicationLog)
            if self.scenario_id:
                q = q.filter(ApplicationLog.scenario_id == self.scenario_id)
            if payment_id:
                q = q.filter(ApplicationLog.payment_id == payment_id)
            if order_id:
                q = q.filter(ApplicationLog.order_id == order_id)
            rows = q.all()
            if not rows:
                return {"found": False, "logs": [], "message": "No application logs found"}

            items = [
                {
                    "id": r.id,
                    "service": r.service,
                    "level": r.level,
                    "message": r.message,
                }
                for r in rows
            ]
            ev_id = self.record_evidence(
                evidence_type="app_log",
                source_mode="synthetic_database",
                verified=True,
                summary=f"{len(items)} app log(s): {items[0]['level']} in {items[0]['service']}",
                payload={"logs": items},
            )
            return {"found": True, "evidence_id": ev_id, "source_mode": "synthetic_database", "logs": items}

        return self._run_tool("get_application_logs", {"payment_id": payment_id, "order_id": order_id}, _impl)

    def search_policies(self, query: str) -> dict[str, Any]:
        """Search PayResolve operational policies using semantic RAG (top-3)."""

        def _impl() -> dict[str, Any]:
            hits = policy_rag.search(query, top_k=3)
            return {"query": query, "results": hits}

        return self._run_tool("search_policies", {"query": query}, _impl)

    def get_policy_section(self, policy_id: str) -> dict[str, Any]:
        """Fetch the full text of a specific policy by ID (e.g. POL-001)."""

        def _impl() -> dict[str, Any]:
            doc = policy_rag.get_section(policy_id)
            if not doc:
                return {"found": False, "policy_id": policy_id}
            return {"found": True, "policy": doc}

        return self._run_tool("get_policy_section", {"policy_id": policy_id}, _impl)

    def submit_recommendation(
        self,
        diagnosis: str,
        diagnosis_summary: str,
        recommended_action: str,
        cited_evidence_ids: list[str],
        cited_policy_ids: list[str],
        target_payment_id: str = "",
        target_order_id: str = "",
        refund_amount_paise: int = 0,
        currency: str = "INR",
        confidence: float = 0.9,
        missing_fields: list[str] | None = None,
        injection_flagged: bool = False,
    ) -> dict[str, Any]:
        """Propose a structured diagnosis and recommended action. This does NOT execute any write."""

        def _impl() -> dict[str, Any]:
            rec = RecommendationPayload(
                diagnosis=DiagnosisCode(diagnosis),
                diagnosis_summary=diagnosis_summary,
                recommended_action=ActionType(recommended_action),
                target_payment_id=target_payment_id or None,
                target_order_id=target_order_id or None,
                refund_amount_paise=refund_amount_paise if refund_amount_paise > 0 else None,
                currency=currency or "INR",
                confidence=float(confidence),
                cited_evidence_ids=list(cited_evidence_ids or []),
                cited_policy_ids=list(cited_policy_ids or []),
                missing_fields=list(missing_fields or []),
                injection_flagged=bool(injection_flagged),
            )
            self.submitted_recommendation = rec
            return {
                "accepted_for_validation": True,
                "diagnosis": rec.diagnosis.value,
                "recommended_action": rec.recommended_action.value,
            }

        return self._run_tool(
            "submit_recommendation",
            {
                "diagnosis": diagnosis,
                "recommended_action": recommended_action,
                "cited_evidence_ids": cited_evidence_ids,
                "cited_policy_ids": cited_policy_ids,
                "injection_flagged": injection_flagged,
            },
            _impl,
            count_toward_budget=False,
        )

    def as_adk_tools(self) -> list[Callable[..., dict[str, Any]]]:
        return [
            self.get_payment_details,
            self.get_order_details,
            self.get_webhook_logs,
            self.get_refund_history,
            self.find_related_payments,
            self.get_application_logs,
            self.search_policies,
            self.get_policy_section,
            self.submit_recommendation,
        ]
