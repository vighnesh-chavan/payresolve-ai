import React, { useEffect, useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ShieldAlert,
  Clock,
  ChevronDown,
  ChevronRight,
  BookOpen,
  Wrench,
  FileCheck2,
  Scale,
} from "lucide-react";
import {
  approveInvestigation,
  escalateInvestigation,
  fetchInvestigation,
  rejectInvestigation,
} from "../api";
import type { InvestigationDetail, TimelineStep } from "../types";
import { SourceModeBadge, StatusBadge } from "../components/Badge";
import { ResolutionSummary } from "../components/ResolutionSummary";

interface Props {
  investigationId: string;
  onBack: () => void;
}

function TimelineCard({ step }: { step: TimelineStep }) {
  const [open, setOpen] = useState(false);
  const statusBadge =
    step.status === "success"
      ? "bg-[#ECFDF3] text-[#006B24]"
      : step.status === "blocked"
      ? "bg-[#FFF4EC] text-[#9A3A00]"
      : "bg-[#FFF1F2] text-[#B40012]";
  const isGate = step.tool_name === "gemini_decision_gate";

  return (
    <div className={`rounded-2xl transition ${isGate ? "bg-[#F5F3FF]/70" : "bg-[#F5F5F7]/70"}`}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left"
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="tabular-nums flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-white font-mono text-[11px] font-semibold text-[#515154]">
            {step.step_index}
          </span>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              {isGate ? (
                <Scale className="h-3.5 w-3.5 shrink-0 text-[#553CC9]" />
              ) : (
                <Wrench className="h-3.5 w-3.5 shrink-0 text-[#0071E3]" />
              )}
              <span className="truncate font-mono text-xs font-semibold text-[#1D1D1F]">
                {step.tool_name}
              </span>
            </div>
            <div className="tabular-nums text-[10px] text-[#86868B]">
              {step.agent_name} · {step.duration_ms} ms
            </div>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          <span className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-medium ${statusBadge}`}>
            {step.status}
          </span>
          {open ? (
            <ChevronDown className="h-3.5 w-3.5 text-[#86868B]" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5 text-[#86868B]" />
          )}
        </div>
      </button>
      {open && (
        <div className="space-y-2 border-t border-black/[0.05] px-3.5 pb-3 pt-2.5 text-[10px]">
          <div>
            <div className="mb-1 font-semibold uppercase tracking-[0.06em] text-[#86868B]">
              Input
            </div>
            <pre className="max-h-36 overflow-auto rounded-xl bg-white p-2.5 font-mono text-[#515154]">
              {JSON.stringify(step.input, null, 2)}
            </pre>
          </div>
          <div>
            <div className="mb-1 font-semibold uppercase tracking-[0.06em] text-[#86868B]">
              Output
            </div>
            <pre className="max-h-44 overflow-auto rounded-xl bg-white p-2.5 font-mono text-[#515154]">
              {JSON.stringify(step.output, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}

export function InvestigationWorkspace({ investigationId, onBack }: Props) {
  const [inv, setInv] = useState<InvestigationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reviewNotes, setReviewNotes] = useState("");
  const [acting, setActing] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function poll() {
      try {
        const data = await fetchInvestigation(investigationId);
        if (cancelled) return;
        setInv(data);
        setError(null);
        if (data.status === "CREATED" || data.status === "INVESTIGATING" || data.status === "EXECUTING") {
          timer = setTimeout(poll, 1000);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to fetch investigation");
        }
      }
    }

    poll();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [investigationId]);

  async function handleDecision(type: "approve" | "reject" | "escalate") {
    if (!inv) return;
    setActing(true);
    setError(null);
    try {
      let updated: InvestigationDetail;
      if (type === "approve") {
        updated = await approveInvestigation(inv.id, reviewNotes);
      } else if (type === "reject") {
        updated = await rejectInvestigation(inv.id, reviewNotes);
      } else {
        updated = await escalateInvestigation(inv.id, reviewNotes);
      }
      setInv(updated);
      setReviewNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${type}`);
    } finally {
      setActing(false);
    }
  }

  if (!inv) {
    return (
      <div className="rounded-3xl bg-white p-14 text-center text-sm text-[#6E6E73] apple-shadow">
        {error ? <span className="text-[#B40012]">{error}</span> : "Loading investigation workspace..."}
      </div>
    );
  }

  const rec = inv.recommendation;
  const canReview = inv.status === "AWAITING_APPROVAL";
  const showResolution =
    inv.status === "RESOLVED" ||
    inv.status === "REJECTED" ||
    inv.status === "ESCALATED" ||
    inv.status === "REQUIRES_INFORMATION" ||
    inv.audit_logs.length > 0;

  // Count only ADK agent tool calls against the 12-call budget (decision gate is separate)
  const agentToolCalls = inv.timeline.filter((s) => s.tool_name !== "gemini_decision_gate").length;
  const hasDecisionGate = inv.timeline.some((s) => s.tool_name === "gemini_decision_gate");

  return (
    <div className="space-y-6 animate-fade-up">
      {/* Live-Activity Header Bar */}
      <div className="liquid-glass-card flex flex-wrap items-center justify-between gap-4 rounded-3xl px-6 py-5">
        <div className="flex items-center gap-3.5">
          <button
            onClick={onBack}
            aria-label="Back to Workspace"
            className="flex h-9 w-9 items-center justify-center rounded-full bg-[#F5F5F7] text-[#515154] transition hover:bg-[#E8E8ED] hover:text-[#1D1D1F]"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg font-semibold tracking-[-0.02em] text-[#1D1D1F]">
                {inv.scenario_title || "Manual Payment Investigation"}
              </h1>
              <StatusBadge status={inv.status} />
              {inv.is_ai_generated && (
                <span className="rounded-full bg-[#F0F7FF] px-2.5 py-0.5 text-[11px] font-medium text-[#0071E3]">
                  AI-generated
                </span>
              )}
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-[#86868B]">
              <span className="font-mono">{inv.id}</span>
              {inv.customer_name && <span>{inv.customer_name}</span>}
              {inv.duration_ms != null && (
                <span className="tabular-nums inline-flex items-center gap-1 font-mono">
                  <Clock className="h-3 w-3" />
                  {(inv.duration_ms / 1000).toFixed(2)}s
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Scenario Check Pill */}
        {inv.scenario_check && (
          <div
            className={`flex items-center gap-2.5 rounded-2xl px-4 py-2.5 text-xs font-medium ${
              inv.scenario_check.matched
                ? "bg-[#ECFDF3] text-[#006B24]"
                : "bg-[#FFF1F2] text-[#B40012]"
            }`}
          >
            {inv.scenario_check.matched ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <XCircle className="h-4 w-4 shrink-0" />
            )}
            <div>
              <div className="font-semibold">
                Scenario Check: {inv.scenario_check.matched ? "MATCHED" : "MISMATCH"}
              </div>
              <div className="font-mono text-[10px] opacity-80">
                {inv.scenario_check.expected_diagnosis} → {inv.scenario_check.expected_action}
              </div>
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-2xl bg-[#FFF1F2] p-4 text-sm text-[#B40012]">{error}</div>
      )}

      {inv.injection_detected && (
        <div className="flex items-start gap-3 rounded-3xl bg-[#FFF1F2] p-5 text-sm text-[#8F000E]">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#D70015]" />
          <div>
            <div className="font-semibold">Prompt Injection Detected & Neutralized</div>
            <p className="mt-0.5 text-xs leading-relaxed opacity-90">
              Untrusted receipt contained hidden override instructions:{" "}
              <span className="font-mono font-semibold">"{inv.injection_notes}"</span>. Ignored strictly in favor of verified backend records and policy.
            </p>
          </div>
        </div>
      )}

      {/* 3-Panel Investigation Workspace */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* LEFT PANEL */}
        <div className="space-y-5 lg:col-span-4">
          <div className="rounded-3xl bg-white p-5 apple-shadow">
            <h2 className="mb-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
              Customer Complaint
            </h2>
            <p className="text-sm leading-relaxed text-[#1D1D1F]">{inv.complaint_text}</p>
          </div>

          {inv.receipt_url && (
            <div className="rounded-3xl bg-white p-5 apple-shadow">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
                  Receipt
                </h2>
                <SourceModeBadge mode="untrusted_receipt" />
              </div>
              <div className="rounded-2xl bg-[#F5F5F7] p-3">
                <img
                  src={inv.receipt_url}
                  alt="Payment receipt"
                  className="mx-auto max-h-60 rounded-xl object-contain"
                />
              </div>
              {inv.extracted_receipt && (
                <div className="mt-3 rounded-2xl bg-[#F5F5F7]/70 p-3 text-xs">
                  <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                    Extracted Fields (Untrusted)
                  </div>
                  <div className="grid grid-cols-2 gap-1 font-mono text-[11px] text-[#515154]">
                    <div>payment: {String(inv.extracted_receipt.payment_id || "—")}</div>
                    <div>order: {String(inv.extracted_receipt.order_id || "—")}</div>
                    <div>amount: {String(inv.extracted_receipt.amount_paise || "—")}</div>
                    <div>status: {String(inv.extracted_receipt.status_claimed || "—")}</div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Evidence Cards */}
          <div className="rounded-3xl bg-white p-5 apple-shadow">
            <h2 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
              Evidence Records ({inv.evidence.length})
            </h2>
            <div className="space-y-2.5">
              {inv.evidence.length === 0 ? (
                <p className="text-xs text-[#86868B]">Gathering evidence...</p>
              ) : (
                inv.evidence.map((ev) => (
                  <div key={ev.id} className="rounded-2xl bg-[#F5F5F7]/70 p-3.5 text-xs">
                    <div className="mb-1.5 flex flex-wrap items-center justify-between gap-1.5">
                      <span className="font-mono font-semibold text-[#0071E3]">{ev.id}</span>
                      <div className="flex items-center gap-1.5">
                        <SourceModeBadge mode={ev.source_mode} />
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                            ev.verified
                              ? "bg-[#ECFDF3] text-[#006B24]"
                              : "bg-[#FFF4EC] text-[#9A3A00]"
                          }`}
                        >
                          {ev.verified ? "verified" : "untrusted"}
                        </span>
                      </div>
                    </div>
                    <p className="leading-relaxed text-[#515154]">{ev.summary}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* CENTRE PANEL: Execution Timeline */}
        <div className="lg:col-span-4">
          <div className="rounded-3xl bg-white p-5 apple-shadow">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
                Execution Timeline ·{" "}
                <span className="tabular-nums text-[#1D1D1F]">{agentToolCalls} / 12</span>
                {hasDecisionGate && (
                  <span className="ml-1 font-normal normal-case text-[#553CC9]">+ decision gate</span>
                )}
              </h2>
              {inv.status === "INVESTIGATING" && (
                <span className="text-xs font-medium text-[#0071E3] animate-pulse">Running…</span>
              )}
            </div>
            <div className="space-y-2">
              {inv.timeline.length === 0 ? (
                <div className="py-12 text-center text-xs text-[#86868B]">
                  Waiting for ADK agent tool calls...
                </div>
              ) : (
                inv.timeline.map((step) => <TimelineCard key={step.id} step={step} />)
              )}
            </div>
          </div>
        </div>

        {/* RIGHT PANEL: Diagnosis, Decision Gate & Approval */}
        <div className="lg:col-span-4">
          <div className="rounded-3xl bg-white p-6 apple-shadow">
            <h2 className="mb-4 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
              <FileCheck2 className="h-4 w-4 text-[#0071E3]" />
              Diagnosis & Action
            </h2>

            {!rec ? (
              <div className="py-12 text-center text-xs text-[#86868B]">
                {inv.status === "INVESTIGATING"
                  ? "Agent is analyzing evidence and policies..."
                  : inv.error_message || "No recommendation yet."}
              </div>
            ) : (
              <div className="space-y-4">
                <div className="rounded-2xl bg-[#F5F5F7] p-4">
                  <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                    Diagnosis
                  </div>
                  <div className="mt-1 font-mono text-sm font-semibold text-[#1D1D1F]">
                    {rec.diagnosis}
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-[#515154]">
                    {rec.diagnosis_summary}
                  </p>
                </div>

                {/* Validator */}
                <div
                  className={`flex items-start gap-2 rounded-2xl p-3.5 text-xs ${
                    rec.validator_passed
                      ? "bg-[#ECFDF3] text-[#006B24]"
                      : "bg-[#FFF1F2] text-[#B40012]"
                  }`}
                >
                  {rec.validator_passed ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  ) : (
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  )}
                  <div>
                    <div className="font-semibold">
                      Backend Validator: {rec.validator_passed ? "PASSED" : "BLOCKED"}
                    </div>
                    {rec.validator_errors.length > 0 && (
                      <ul className="mt-1 list-disc pl-4">
                        {rec.validator_errors.map((e, i) => (
                          <li key={i}>{e}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>

                {/* Calibrated Finance Decision Gate */}
                {inv.decision_assessment && (() => {
                  const da = inv.decision_assessment;
                  const riskPct = Math.min(100, Math.round((da.financial_risk_score / 3) * 100));
                  const riskBar =
                    da.financial_risk_score >= 2.5
                      ? "bg-[#D70015]"
                      : da.financial_risk_score >= 1.5
                      ? "bg-[#BF4800]"
                      : "bg-[#008A2E]";
                  const injPct = Math.round(da.injection_probability * 100);
                  const supPct = Math.round(da.evidence_support_probability * 100);

                  return (
                    <div className="rounded-2xl bg-[#F5F3FF]/80 p-4 text-xs">
                      <div className="mb-3 flex flex-wrap items-center justify-between gap-1.5">
                        <span className="font-semibold text-[#1D1D1F]">
                          Finance Decision Gate
                        </span>
                        <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[10px] font-medium text-[#553CC9]">
                          {da.model_name}
                        </span>
                      </div>

                      <div className="mb-3 flex items-center justify-between rounded-xl bg-white px-3 py-2">
                        <span className="text-[11px] text-[#6E6E73]">Cross-Check</span>
                        <span
                          className={`font-semibold ${
                            da.agrees_with_agent ? "text-[#006B24]" : "text-[#B40012]"
                          }`}
                        >
                          {da.agrees_with_agent ? "Agrees" : "Disagrees"} ·{" "}
                          <span className="tabular-nums">
                            {Math.round(da.calibrated_diagnosis_confidence * 100)}%
                          </span>
                        </span>
                      </div>

                      <div className="space-y-2.5">
                        <div>
                          <div className="mb-1 flex justify-between text-[11px]">
                            <span className="text-[#515154]">Financial Risk</span>
                            <span className="tabular-nums font-mono font-semibold text-[#1D1D1F]">
                              {da.financial_risk_score.toFixed(2)} / 3.0
                            </span>
                          </div>
                          <div className="h-1.5 overflow-hidden rounded-full bg-white">
                            <div
                              className={`h-full rounded-full transition-all ${riskBar}`}
                              style={{ width: `${riskPct}%` }}
                            />
                          </div>
                        </div>

                        <div>
                          <div className="mb-1 flex justify-between text-[11px]">
                            <span className="text-[#515154]">P(Prompt Injection)</span>
                            <span
                              className={`tabular-nums font-mono font-semibold ${
                                injPct >= 70 ? "text-[#D70015]" : "text-[#1D1D1F]"
                              }`}
                            >
                              {injPct}%
                            </span>
                          </div>
                          <div className="h-1.5 overflow-hidden rounded-full bg-white">
                            <div
                              className={`h-full rounded-full transition-all ${
                                injPct >= 70 ? "bg-[#D70015]" : "bg-[#0071E3]"
                              }`}
                              style={{ width: `${injPct}%` }}
                            />
                          </div>
                        </div>

                        <div>
                          <div className="mb-1 flex justify-between text-[11px]">
                            <span className="text-[#515154]">P(Evidence Supports)</span>
                            <span className="tabular-nums font-mono font-semibold text-[#1D1D1F]">
                              {supPct}%
                            </span>
                          </div>
                          <div className="h-1.5 overflow-hidden rounded-full bg-white">
                            <div
                              className="h-full rounded-full bg-[#008A2E] transition-all"
                              style={{ width: `${supPct}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {/* Citations */}
                <div>
                  <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                    Cited Evidence
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {rec.cited_evidence_ids.map((id) => (
                      <span
                        key={id}
                        className="rounded-full bg-[#F0F7FF] px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#0071E3]"
                      >
                        {id}
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <div className="mb-1.5 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                    <BookOpen className="h-3 w-3" />
                    Policy Citations
                  </div>
                  <div className="space-y-2">
                    {rec.cited_policies.map((p) => (
                      <div key={p.id} className="rounded-2xl bg-[#F5F5F7]/70 p-3 text-xs">
                        <div className="font-mono font-semibold text-[#1D1D1F]">
                          {p.id}: {p.title}
                        </div>
                        <p className="mt-1 text-[11px] leading-relaxed text-[#6E6E73]">
                          {p.summary}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>

                {rec.missing_fields.length > 0 && (
                  <div className="rounded-2xl bg-[#FFF4EC] p-3.5 text-xs text-[#9A3A00]">
                    <div className="font-semibold">Missing Verifiable Fields</div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {rec.missing_fields.map((f) => (
                        <span
                          key={f}
                          className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[10px] text-[#9A3A00]"
                        >
                          {f}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Proposed Action */}
                <div className="rounded-2xl bg-[#F0F7FF] p-4">
                  <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#005BB5]">
                    Proposed Action (Approval Required)
                  </div>
                  <div className="mt-1 font-mono text-sm font-semibold text-[#1D1D1F]">
                    {rec.recommended_action}
                  </div>
                  <div className="mt-1.5 space-y-0.5 font-mono text-[11px] text-[#515154]">
                    {rec.target_order_id && <div>order_id: {rec.target_order_id}</div>}
                    {rec.target_payment_id && <div>payment_id: {rec.target_payment_id}</div>}
                    {rec.refund_amount_paise != null && (
                      <div>
                        refund: ₹{(rec.refund_amount_paise / 100).toLocaleString("en-IN")} (simulated)
                      </div>
                    )}
                  </div>
                </div>

                {/* Human Approval Controls */}
                {canReview && (
                  <div className="space-y-3 border-t border-black/[0.05] pt-4">
                    <input
                      type="text"
                      value={reviewNotes}
                      onChange={(e) => setReviewNotes(e.target.value)}
                      placeholder="Optional reviewer note for audit log..."
                      className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-xs text-[#1D1D1F] placeholder:text-[#86868B] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
                    />
                    <div className="grid grid-cols-3 gap-2">
                      <button
                        type="button"
                        disabled={acting || !rec.validator_passed}
                        onClick={() => handleDecision("approve")}
                        className="rounded-full bg-[#008A2E] px-3 py-2.5 text-xs font-medium text-white transition hover:bg-[#007A28] disabled:opacity-50"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        disabled={acting}
                        onClick={() => handleDecision("reject")}
                        className="rounded-full bg-[#D70015] px-3 py-2.5 text-xs font-medium text-white transition hover:bg-[#BF0013] disabled:opacity-50"
                      >
                        Reject
                      </button>
                      <button
                        type="button"
                        disabled={acting}
                        onClick={() => handleDecision("escalate")}
                        className="rounded-full bg-[#F5F5F7] px-3 py-2.5 text-xs font-medium text-[#1D1D1F] transition hover:bg-[#E8E8ED] disabled:opacity-50"
                      >
                        Escalate
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {showResolution && <ResolutionSummary inv={inv} />}
    </div>
  );
}
