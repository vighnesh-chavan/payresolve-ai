import React, { useEffect, useState } from "react";
import { Plus, RefreshCw, ShieldAlert, ChevronRight, RotateCcw } from "lucide-react";
import { fetchDashboard, resetDemoData } from "../api";
import type { DashboardData } from "../types";
import { StatusBadge } from "../components/Badge";

interface Props {
  onNewInvestigation: () => void;
  onOpenInvestigation: (id: string) => void;
}

export function Dashboard({ onNewInvestigation, onOpenInvestigation }: Props) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setData(await fetchDashboard());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleReset() {
    if (!confirm("Reset all demo investigations and custom scenarios back to presets?")) return;
    try {
      await resetDemoData();
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "Reset failed");
    }
  }

  const counts = data?.counts;

  return (
    <div className="space-y-8 animate-fade-up">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.1em] text-[#6E6E73]">
            Investigation Workspace
          </p>
          <h1 className="mt-1 text-3xl font-semibold tracking-[-0.03em] text-[#1D1D1F] sm:text-4xl">
            Disputes
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleReset}
            className="liquid-glass-light inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-medium text-[#515154] transition hover:text-[#111111]"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            onClick={load}
            className="liquid-glass-light inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-medium text-[#515154] transition hover:text-[#111111]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button
            onClick={onNewInvestigation}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#0071E3] px-5 py-2 text-xs font-medium text-white transition hover:bg-[#0077ED] active:scale-[0.98]"
          >
            <Plus className="h-3.5 w-3.5" />
            New Investigation
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl bg-[#FFF1F2] p-4 text-sm text-[#B40012]">
          {error}
        </div>
      )}

      {/* Quiet Apple KPI Strip */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
        {[
          { label: "Total Cases", value: counts?.total ?? 0, accent: "text-[#1D1D1F]" },
          { label: "Awaiting Approval", value: counts?.awaiting_approval ?? 0, accent: "text-[#BF4800]" },
          { label: "Resolved", value: counts?.resolved ?? 0, accent: "text-[#006B24]" },
          { label: "Escalated", value: counts?.escalated ?? 0, accent: "text-[#553CC9]" },
          { label: "Scenarios Ready", value: counts?.scenarios_total ?? 0, accent: "text-[#0071E3]" },
        ].map((card) => (
          <div
            key={card.label}
            className="liquid-glass-card rounded-2xl p-5 transition hover:-translate-y-0.5"
          >
            <div className="text-xs font-medium text-[#6E6E73]">{card.label}</div>
            <div className={`tabular-nums mt-2 text-3xl font-semibold tracking-[-0.03em] ${card.accent}`}>
              {card.value}
            </div>
          </div>
        ))}
      </div>

      {/* Investigations List */}
      <div className="overflow-hidden rounded-3xl bg-white apple-shadow">
        <div className="flex items-center justify-between border-b border-black/[0.05] px-6 py-4">
          <h2 className="text-sm font-semibold tracking-[-0.01em] text-[#1D1D1F]">
            Recent Investigations
          </h2>
          <span className="text-xs text-[#86868B] tabular-nums">
            {data?.investigations.length ?? 0} cases
          </span>
        </div>

        {!data || data.investigations.length === 0 ? (
          <div className="px-6 py-20 text-center">
            <p className="text-base font-medium text-[#1D1D1F]">No investigations yet</p>
            <p className="mx-auto mt-1.5 max-w-sm text-sm text-[#6E6E73]">
              Start from a preset dispute, upload a receipt, or have Gemini generate a brand-new scenario live.
            </p>
            <button
              onClick={onNewInvestigation}
              className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#0071E3] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-[#0077ED]"
            >
              <Plus className="h-4 w-4" />
              New Investigation
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-black/[0.05] text-[11px] font-medium uppercase tracking-[0.06em] text-[#86868B]">
                <tr>
                  <th className="px-6 py-3.5">Case</th>
                  <th className="px-6 py-3.5">Customer</th>
                  <th className="px-6 py-3.5">Diagnosis</th>
                  <th className="px-6 py-3.5">Action</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5 text-right">Latency</th>
                  <th className="w-10 px-4 py-3.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-black/[0.04]">
                {data.investigations.map((inv) => (
                  <tr
                    key={inv.id}
                    onClick={() => onOpenInvestigation(inv.id)}
                    className="group cursor-pointer transition hover:bg-[#F5F5F7]/70"
                  >
                    <td className="px-6 py-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium text-[#1D1D1F]">{inv.scenario_title}</span>
                        {inv.is_ai_generated && (
                          <span className="rounded-full bg-[#F0F7FF] px-2 py-0.5 text-[10px] font-medium text-[#0071E3]">
                            AI-generated
                          </span>
                        )}
                        {inv.injection_detected && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-[#FFF1F2] px-2 py-0.5 text-[10px] font-medium text-[#B40012]">
                            <ShieldAlert className="h-3 w-3" />
                            Injection Flagged
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 font-mono text-[11px] text-[#86868B]">{inv.id}</div>
                    </td>
                    <td className="px-6 py-4 text-[13px] text-[#515154]">{inv.customer_name}</td>
                    <td className="px-6 py-4 font-mono text-xs text-[#515154]">
                      {inv.diagnosis || "—"}
                    </td>
                    <td className="px-6 py-4 font-mono text-xs text-[#515154]">
                      {inv.recommended_action || "—"}
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={inv.status} />
                    </td>
                    <td className="tabular-nums px-6 py-4 text-right font-mono text-xs text-[#86868B]">
                      {inv.duration_ms != null ? `${(inv.duration_ms / 1000).toFixed(2)}s` : "—"}
                    </td>
                    <td className="px-4 py-4 text-right">
                      <ChevronRight className="h-4 w-4 text-[#C7C7CC] transition group-hover:translate-x-0.5 group-hover:text-[#0071E3]" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
