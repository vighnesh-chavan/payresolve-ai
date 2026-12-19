import React, { useEffect, useState } from "react";
import { ArrowLeft, Sparkles, Upload, Play } from "lucide-react";
import {
  createInvestigation,
  fetchScenarios,
  getCachedScenarios,
  startInvestigation,
} from "../api";
import type { ScenarioItem } from "../types";
import { formatRupees, SourceModeBadge } from "../components/Badge";
import { ScenarioBuilder } from "../components/ScenarioBuilder";

interface Props {
  onBack: () => void;
  onStarted: (investigationId: string) => void;
}

export function NewInvestigation({ onBack, onStarted }: Props) {
  const cachedScenarios = getCachedScenarios();
  const [scenarios, setScenarios] = useState<ScenarioItem[]>(cachedScenarios ?? []);
  const [loading, setLoading] = useState<boolean>(cachedScenarios === null);
  const [showBuilder, setShowBuilder] = useState(false);

  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("");
  const [complaintText, setComplaintText] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [paymentId, setPaymentId] = useState("");
  const [orderId, setOrderId] = useState("");
  const [receiptFile, setReceiptFile] = useState<File | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadScenarios(force = false) {
    if (scenarios.length === 0) setLoading(true);
    try {
      setError(null);
      const list = await fetchScenarios({ force });
      setScenarios(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load scenarios");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadScenarios(false);
  }, []);

  function selectScenario(s: ScenarioItem) {
    setSelectedScenarioId(s.id);
    setComplaintText(s.complaint_text);
    setCustomerName(s.customer_name);
    setPaymentId(s.preview_records.payments[0]?.id || "");
    setOrderId(s.preview_records.orders[0]?.id || "");
  }

  async function launchScenarioDirectly(s: ScenarioItem) {
    setShowBuilder(false);
    setSubmitting(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("scenario_id", s.id);
      const inv = await createInvestigation(form);
      await startInvestigation(inv.id);
      onStarted(inv.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start investigation");
      setSubmitting(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const form = new FormData();
      if (selectedScenarioId) form.append("scenario_id", selectedScenarioId);
      if (complaintText.trim()) form.append("complaint_text", complaintText.trim());
      if (customerName.trim()) form.append("customer_name", customerName.trim());
      if (paymentId.trim()) form.append("provided_payment_id", paymentId.trim());
      if (orderId.trim()) form.append("provided_order_id", orderId.trim());
      if (receiptFile) form.append("receipt_file", receiptFile);

      const inv = await createInvestigation(form);
      await startInvestigation(inv.id);
      onStarted(inv.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start investigation");
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-8 animate-fade-up">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <button
            onClick={onBack}
            aria-label="Back to Workspace"
            className="flex h-9 w-9 items-center justify-center rounded-full bg-white text-[#515154] apple-shadow transition hover:text-[#1D1D1F]"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.1em] text-[#6E6E73]">
              Start Dispute Analysis
            </p>
            <h1 className="mt-0.5 text-2xl font-semibold tracking-[-0.03em] text-[#1D1D1F] sm:text-3xl">
              New Investigation
            </h1>
          </div>
        </div>
        <button
          onClick={() => setShowBuilder(true)}
          className="inline-flex items-center gap-2 rounded-full bg-[#0071E3] px-5 py-2.5 text-xs font-medium text-white transition hover:bg-[#0077ED] active:scale-[0.98]"
        >
          <Sparkles className="h-3.5 w-3.5" />
          Create Scenario (Gemini)
        </button>
      </div>

      {error && (
        <div className="rounded-2xl bg-[#FFF1F2] p-4 text-sm text-[#B40012]">{error}</div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Scenarios Gallery */}
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between px-1">
            <h2 className="text-sm font-semibold tracking-[-0.01em] text-[#1D1D1F]">
              Scenarios Gallery
            </h2>
            <span className="tabular-nums text-xs text-[#86868B]">
              {loading && scenarios.length === 0 ? "Loading..." : `${scenarios.length} available`}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {loading && scenarios.length === 0
              ? Array.from({ length: 4 }).map((_, idx) => (
                  <div
                    key={idx}
                    className="flex animate-pulse flex-col justify-between rounded-2xl bg-white p-5 apple-shadow"
                  >
                    <div>
                      <div className="flex gap-2">
                        <div className="h-4 w-14 rounded-full bg-[#ECEEF2]" />
                        <div className="h-4 w-24 rounded-full bg-[#E8F1FD]" />
                      </div>
                      <div className="mt-4 h-4 w-4/5 rounded bg-[#ECEEF2]" />
                      <div className="mt-2 h-3 w-1/2 rounded bg-[#F1F3F6]" />
                      <div className="mt-3 h-3 w-full rounded bg-[#F1F3F6]" />
                      <div className="mt-1.5 h-3 w-2/3 rounded bg-[#F1F3F6]" />
                    </div>
                    <div className="mt-5 flex items-center justify-between border-t border-black/[0.05] pt-3">
                      <div className="h-3 w-24 rounded bg-[#F1F3F6]" />
                      <div className="h-7 w-24 rounded-full bg-[#ECEEF2]" />
                    </div>
                  </div>
                ))
              : scenarios.length === 0
              ? (
                  <div className="col-span-full flex flex-col items-center justify-center rounded-2xl bg-white p-10 text-center apple-shadow">
                    <p className="text-sm font-medium text-[#1D1D1F]">No scenarios loaded</p>
                    <p className="mt-1 text-xs text-[#6E6E73]">
                      Click retry to fetch the preset and generated scenarios.
                    </p>
                    <button
                      type="button"
                      onClick={() => loadScenarios(true)}
                      className="mt-4 rounded-full bg-[#1D1D1F] px-4 py-2 text-xs font-medium text-white transition hover:bg-[#0071E3]"
                    >
                      Retry
                    </button>
                  </div>
                )
              : scenarios.map((s) => {
              const active = selectedScenarioId === s.id;
              return (
                <div
                  key={s.id}
                  onClick={() => selectScenario(s)}
                  className={`flex cursor-pointer flex-col justify-between rounded-2xl bg-white p-5 transition duration-200 ${
                    active
                      ? "ring-2 ring-[#0071E3] apple-shadow-hover"
                      : "apple-shadow hover:apple-shadow-hover"
                  }`}
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {s.is_ai_generated ? (
                        <span className="rounded-full bg-[#F0F7FF] px-2.5 py-0.5 text-[10px] font-medium text-[#0071E3]">
                          AI-generated
                        </span>
                      ) : (
                        <span className="rounded-full bg-[#F5F5F7] px-2.5 py-0.5 text-[10px] font-medium text-[#515154]">
                          Preset
                        </span>
                      )}
                      <SourceModeBadge mode={s.source_mode} />
                    </div>

                    <h3 className="mt-3 line-clamp-2 text-[14px] font-semibold leading-snug tracking-[-0.01em] text-[#1D1D1F]">
                      {s.title}
                    </h3>
                    <p className="tabular-nums mt-1 text-xs text-[#6E6E73]">
                      {s.customer_name} · {formatRupees(s.amount_paise, s.currency)}
                    </p>
                    <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-[#86868B]">
                      {s.complaint_text}
                    </p>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-black/[0.05] pt-3">
                    <span className="font-mono text-[10px] text-[#86868B]">{s.type}</span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        launchScenarioDirectly(s);
                      }}
                      disabled={submitting}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#1D1D1F] px-3 py-1.5 text-[11px] font-medium text-white transition hover:bg-[#0071E3] disabled:opacity-50"
                    >
                      <Play className="h-3 w-3" />
                      Investigate
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Complaint Form */}
        <form
          onSubmit={handleSubmit}
          className="h-fit space-y-5 rounded-3xl bg-white p-6 apple-shadow lg:col-span-5"
        >
          <div className="flex items-center justify-between border-b border-black/[0.05] pb-4">
            <h2 className="text-sm font-semibold tracking-[-0.01em] text-[#1D1D1F]">
              Investigation Details
            </h2>
            {selectedScenarioId && (
              <button
                type="button"
                onClick={() => {
                  setSelectedScenarioId("");
                  setComplaintText("");
                  setCustomerName("");
                  setPaymentId("");
                  setOrderId("");
                }}
                className="text-xs font-medium text-[#0071E3] hover:underline"
              >
                Clear
              </button>
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#515154]">
              Customer Complaint
            </label>
            <textarea
              required
              rows={4}
              value={complaintText}
              onChange={(e) => setComplaintText(e.target.value)}
              placeholder="Describe the payment dispute (e.g. amount debited via UPI, order shows failed)..."
              className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] placeholder:text-[#86868B] transition focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                Customer Name
              </label>
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="Asha Kulkarni"
                className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 text-sm text-[#1D1D1F] placeholder:text-[#86868B] transition focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-[#515154]">
                Payment ID
              </label>
              <input
                type="text"
                value={paymentId}
                onChange={(e) => setPaymentId(e.target.value)}
                placeholder="pay_sim_... or pay_..."
                className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 font-mono text-xs text-[#1D1D1F] placeholder:text-[#86868B] transition focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#515154]">
              Order ID (optional)
            </label>
            <input
              type="text"
              value={orderId}
              onChange={(e) => setOrderId(e.target.value)}
              placeholder="order_sim_..."
              className="w-full rounded-xl bg-[#F5F5F7] px-3.5 py-2.5 font-mono text-xs text-[#1D1D1F] placeholder:text-[#86868B] transition focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0071E3]/40"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#515154]">
              Receipt Screenshot (optional PNG/JPG)
            </label>
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-2xl border border-dashed border-[#D2D2D7] bg-[#F5F5F7]/60 px-4 py-4 text-xs text-[#6E6E73] transition hover:border-[#0071E3] hover:bg-[#F0F7FF]/40">
              <Upload className="h-4 w-4 text-[#86868B]" />
              <span>{receiptFile ? receiptFile.name : "Choose receipt image"}</span>
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="hidden"
                onChange={(e) => setReceiptFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-full bg-[#0071E3] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#0077ED] disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {submitting ? "Starting Investigation..." : "Run Investigation"}
          </button>
        </form>
      </div>

      {showBuilder && (
        <ScenarioBuilder
          onClose={() => setShowBuilder(false)}
          onCreated={(scn) => {
            setScenarios((prev) => [scn, ...prev]);
          }}
          onInvestigate={(scn) => launchScenarioDirectly(scn)}
        />
      )}
    </div>
  );
}
