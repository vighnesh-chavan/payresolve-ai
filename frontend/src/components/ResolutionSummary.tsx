import React from "react";
import { CheckCircle2, FileText, Mail } from "lucide-react";
import type { InvestigationDetail } from "../types";

export function ResolutionSummary({ inv }: { inv: InvestigationDetail }) {
  const beforeOrder = (inv.before_state?.order as Record<string, unknown> | null) || null;
  const afterOrder = (inv.after_state?.order as Record<string, unknown> | null) || null;
  const beforeRefunds = (inv.before_state?.refunds as Array<Record<string, unknown>> | undefined) || [];
  const afterRefunds = (inv.after_state?.refunds as Array<Record<string, unknown>> | undefined) || [];

  return (
    <div className="space-y-6 rounded-3xl bg-white p-6 apple-shadow sm:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-black/[0.05] pb-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#ECFDF3] text-[#006B24]">
            <CheckCircle2 className="h-4 w-4" />
          </div>
          <h3 className="text-base font-semibold tracking-[-0.01em] text-[#1D1D1F]">
            Resolution Summary & Audit Trail
          </h3>
        </div>
        {inv.actions.length > 0 && (
          <span className="rounded-full bg-[#F5F5F7] px-3 py-1 font-mono text-[11px] font-medium text-[#515154]">
            {inv.actions[0].idempotency_key}
          </span>
        )}
      </div>

      {/* Before / After State Comparison */}
      {(inv.before_state || inv.after_state) && (
        <div>
          <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
            Verified Before / After Database State
          </h4>
          <div className="overflow-hidden rounded-2xl border border-black/[0.06]">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F5F5F7] text-[#6E6E73]">
                <tr>
                  <th className="px-4 py-3 font-medium">Entity</th>
                  <th className="px-4 py-3 font-medium">Before</th>
                  <th className="px-4 py-3 font-medium">After Verified Execution</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-black/[0.05]">
                {beforeOrder && afterOrder && (
                  <tr>
                    <td className="px-4 py-3 font-mono text-[#1D1D1F]">
                      Order {String(beforeOrder.id)}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-[#FFF1F2] px-2.5 py-0.5 font-mono text-[11px] text-[#B40012]">
                        {String(beforeOrder.status)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-[#ECFDF3] px-2.5 py-0.5 font-mono text-[11px] font-medium text-[#006B24]">
                        {String(afterOrder.status)}
                      </span>
                    </td>
                  </tr>
                )}
                <tr>
                  <td className="px-4 py-3 font-mono text-[#1D1D1F]">Refunds Count</td>
                  <td className="tabular-nums px-4 py-3 font-mono text-[#6E6E73]">
                    {beforeRefunds.length}
                  </td>
                  <td className="tabular-nums px-4 py-3 font-mono font-semibold text-[#006B24]">
                    {afterRefunds.length}
                    {afterRefunds.length > beforeRefunds.length && (
                      <span className="ml-2 font-sans text-xs font-normal text-[#6E6E73]">
                        (+1 simulated refund: {String(afterRefunds[afterRefunds.length - 1]?.id)})
                      </span>
                    )}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Customer Message */}
      {inv.customer_message && (
        <div className="rounded-2xl bg-[#F0F7FF] p-5">
          <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#005BB5]">
            <Mail className="h-3.5 w-3.5" />
            Customer Resolution Message
          </div>
          <p className="text-sm leading-relaxed text-[#1D1D1F]">{inv.customer_message}</p>
        </div>
      )}

      {/* Audit Trail */}
      <div>
        <div className="mb-3 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#86868B]">
          <FileText className="h-3.5 w-3.5" />
          Immutable Audit Trail ({inv.audit_logs.length} events)
        </div>
        <div className="divide-y divide-black/[0.05] rounded-2xl bg-[#F5F5F7]/70 px-4">
          {inv.audit_logs.map((log) => (
            <div key={log.id} className="flex flex-wrap items-start justify-between gap-2 py-3 text-xs">
              <div className="min-w-0 flex-1">
                <span className="font-mono font-semibold text-[#1D1D1F]">{log.event}</span>
                <span className="ml-2 text-[#86868B]">by {log.actor}</span>
                {log.details && (
                  <pre className="mt-1.5 overflow-x-auto rounded-xl bg-white p-2.5 font-mono text-[10px] text-[#515154]">
                    {JSON.stringify(log.details)}
                  </pre>
                )}
              </div>
              <span className="tabular-nums font-mono text-[11px] text-[#86868B]">
                {log.created_at ? new Date(log.created_at).toLocaleTimeString() : ""}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
