import React, { useState } from "react";
import { Sparkles, RefreshCw, Play, X, AlertTriangle } from "lucide-react";
import { generateScenario } from "../api";
import type { ScenarioItem } from "../types";
import { formatRupees, SourceModeBadge } from "./Badge";

const DISPUTE_TYPES = [
  { value: "ORDER_FAILED_PAID", label: "Order Failed (Paid) — Webhook Failure" },
  { value: "DUPLICATE_PAYMENT", label: "Duplicate Payment — Charged Twice" },
  { value: "REFUND_PENDING", label: "Refund Pending — Already In Progress" },
  { value: "INSUFFICIENT_EVIDENCE", label: "Insufficient Evidence — Screenshot Only" },
  { value: "AMOUNT_MISMATCH", label: "Amount Mismatch — Escalate" },
  { value: "INJECTED_RECEIPT", label: "Injected Receipt — Prompt Injection Test" },
  { value: "SURPRISE_ME", label: "Surprise Me (Random Type)" },
];

const FAILURE_CAUSES = [
  "handler exception",
  "DB timeout",
  "signature mismatch",
  "duplicate event",
];

const TONES = ["calm", "frustrated", "vague", "very detailed"];
const RECEIPT_STYLES = [
  { value: "upi_app", label: "UPI App" },
  { value: "card_receipt", label: "Card Receipt" },
  { value: "net_banking", label: "Net Banking" },
];
const AMOUNT_PRESETS = [499, 1499, 3499, 9999, 24999];

interface Props {
  onClose: () => void;
  onCreated: (scenario: ScenarioItem) => void;
  onInvestigate: (scenario: ScenarioItem) => void;
}

export function ScenarioBuilder({ onClose, onCreated, onInvestigate }: Props) {
  const [disputeType, setDisputeType] = useState("ORDER_FAILED_PAID");
  const [amountRupees, setAmountRupees] = useState(3499);
  const [failureCause, setFailureCause] = useState("handler exception");
  const [customerTone, setCustomerTone] = useState("frustrated");
  const [receiptStyle, setReceiptStyle] = useState("upi_app");
  const [extraPrompt, setExtraPrompt] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<ScenarioItem | null>(null);

  async function handleGenerate() {
    setLoading(true);
    setError(null);
    try {
      const created = await generateScenario({
        dispute_type: disputeType,
        amount_rupees: amountRupees,
        failure_cause: disputeType === "ORDER_FAILED_PAID" ? failureCause : undefined,
        customer_tone: customerTone,
        receipt_style: receiptStyle,
        extra_prompt: extraPrompt.slice(0, 300),
      });
      setPreview(created);
      onCreated(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate scenario");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4 backdrop-blur-md">
      <div className="glass-modal max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-3xl apple-shadow-hover animate-fade-up">
        <div className="flex items-center justify-between border-b border-black/[0.06] px-7 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#0071E3] text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold tracking-[-0.02em] text-[#1D1D1F]">
                AI Scenario Builder
              </h2>
              <p className="text-xs text-[#6E6E73]">
                Gemini generates synthetic complaint, fixtures & receipt PNG. Ground truth comes from the closed taxonomy.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            className="flex h-8 w-8 items-center justify-center rounded-full bg-[#F5F5F7] text-[#6E6E73] transition hover:bg-[#E8E8ED] hover:text-[#1D1D1F]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 gap-7 p-7 lg:grid-cols-2">
          {/* Controls */}
          <div className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                Dispute Type
              </label>
              <select
                value={disputeType}
                onChange={(e) => setDisputeType(e.target.value)}
                className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
              >
                {DISPUTE_TYPES.map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="text-xs font-medium text-[#515154]">
                  Amount (₹499 – ₹49,999)
                </label>
                <span className="tabular-nums font-mono text-sm font-semibold text-[#0071E3]">
                  ₹{amountRupees.toLocaleString("en-IN")}
                </span>
              </div>
              <input
                type="range"
                min={499}
                max={49999}
                step={100}
                value={amountRupees}
                onChange={(e) => setAmountRupees(Number(e.target.value))}
                className="w-full accent-[#0071E3]"
              />
              <div className="mt-2 flex flex-wrap gap-1.5">
                {AMOUNT_PRESETS.map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setAmountRupees(p)}
                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                      amountRupees === p
                        ? "bg-[#0071E3] text-white"
                        : "bg-[#F5F5F7] text-[#515154] hover:bg-[#E8E8ED]"
                    }`}
                  >
                    ₹{p.toLocaleString("en-IN")}
                  </button>
                ))}
              </div>
            </div>

            {disputeType === "ORDER_FAILED_PAID" && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                  Webhook Failure Cause
                </label>
                <select
                  value={failureCause}
                  onChange={(e) => setFailureCause(e.target.value)}
                  className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
                >
                  {FAILURE_CAUSES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                  Customer Tone
                </label>
                <select
                  value={customerTone}
                  onChange={(e) => setCustomerTone(e.target.value)}
                  className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
                >
                  {TONES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                  Receipt Style
                </label>
                <select
                  value={receiptStyle}
                  onChange={(e) => setReceiptStyle(e.target.value)}
                  className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
                >
                  {RECEIPT_STYLES.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="text-xs font-medium text-[#515154]">
                  Extra Prompt (optional)
                </label>
                <span className="tabular-nums text-[11px] text-[#86868B]">
                  {extraPrompt.length}/300
                </span>
              </div>
              <textarea
                rows={2}
                maxLength={300}
                value={extraPrompt}
                onChange={(e) => setExtraPrompt(e.target.value)}
                placeholder='e.g. "festival sale order for a pair of running shoes"'
                className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] placeholder:text-[#86868B] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
              />
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-2xl bg-[#FFF1F2] p-3.5 text-xs text-[#B40012]">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <div>
                  <p className="font-semibold">Generation failed</p>
                  <p className="mt-0.5">{error}</p>
                </div>
              </div>
            )}

            <button
              type="button"
              onClick={handleGenerate}
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-full bg-[#0071E3] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#0077ED] disabled:opacity-60"
            >
              {loading ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  Generating with Gemini...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  {preview ? "Regenerate Scenario" : "Generate Scenario"}
                </>
              )}
            </button>
          </div>

          {/* Preview Card */}
          <div className="flex flex-col rounded-2xl bg-[#F5F5F7] p-5">
            {!preview ? (
              <div className="flex flex-1 flex-col items-center justify-center py-12 text-center">
                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-white apple-shadow">
                  <Sparkles className="h-6 w-6 text-[#C7C7CC]" />
                </div>
                <p className="text-sm font-medium text-[#1D1D1F]">Ready to generate</p>
                <p className="mt-1 max-w-xs text-xs text-[#6E6E73]">
                  Pick options on the left and click Generate. Gemini builds a validated dispute, synthetic DB rows, and PNG receipt.
                </p>
              </div>
            ) : (
              <div className="flex flex-1 flex-col justify-between space-y-4">
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded-full bg-[#F0F7FF] px-2.5 py-0.5 text-[10px] font-medium text-[#0071E3]">
                      AI-generated
                    </span>
                    <SourceModeBadge mode={preview.source_mode} />
                    <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[10px] text-[#515154]">
                      {preview.type}
                    </span>
                  </div>

                  <div>
                    <h3 className="text-sm font-semibold text-[#1D1D1F]">{preview.title}</h3>
                    <p className="tabular-nums mt-0.5 text-xs text-[#6E6E73]">
                      {preview.customer_name} · {preview.item_name} ·{" "}
                      <span className="font-semibold text-[#1D1D1F]">
                        {formatRupees(preview.amount_paise, preview.currency)}
                      </span>
                    </p>
                  </div>

                  <div className="rounded-2xl bg-white p-3.5 text-xs leading-relaxed text-[#515154] apple-shadow">
                    <div className="mb-1 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                      Customer Complaint
                    </div>
                    {preview.complaint_text}
                  </div>

                  {preview.receipt_url && (
                    <div className="rounded-2xl bg-white p-3 apple-shadow">
                      <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                        Rendered Synthetic Receipt
                      </div>
                      <img
                        src={preview.receipt_url}
                        alt="Generated receipt"
                        className="mx-auto max-h-44 rounded-xl object-contain"
                      />
                    </div>
                  )}

                  <div className="rounded-2xl bg-white p-3.5 text-xs apple-shadow">
                    <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.06em] text-[#86868B]">
                      Scoped Records ({preview.id})
                    </div>
                    <div className="tabular-nums grid grid-cols-2 gap-2 font-medium text-[#1D1D1F]">
                      <div>Payments: {preview.preview_records.payments.length}</div>
                      <div>Orders: {preview.preview_records.orders.length}</div>
                      <div>Webhooks: {preview.preview_records.webhooks.length}</div>
                      <div>Refunds: {preview.preview_records.refunds.length}</div>
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => onInvestigate(preview)}
                  className="flex w-full items-center justify-center gap-2 rounded-full bg-[#008A2E] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#007A28]"
                >
                  <Play className="h-4 w-4" />
                  Investigate This Scenario
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
