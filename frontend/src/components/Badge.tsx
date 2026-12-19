import React from "react";

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, { dot: string; cls: string }> = {
    CREATED: { dot: "bg-[#86868B]", cls: "bg-[#F5F5F7] text-[#6E6E73]" },
    INVESTIGATING: { dot: "bg-[#0071E3] animate-pulse", cls: "bg-[#0071E3]/10 text-[#0071E3]" },
    AWAITING_APPROVAL: { dot: "bg-[#BF4800]", cls: "bg-[#FFF4EC] text-[#9A3A00]" },
    APPROVED: { dot: "bg-[#0071E3]", cls: "bg-[#0071E3]/10 text-[#0071E3]" },
    EXECUTING: { dot: "bg-[#0071E3] animate-pulse", cls: "bg-[#0071E3]/10 text-[#0071E3]" },
    RESOLVED: { dot: "bg-[#008A2E]", cls: "bg-[#ECFDF3] text-[#006B24]" },
    REJECTED: { dot: "bg-[#D70015]", cls: "bg-[#FFF1F2] text-[#B40012]" },
    ESCALATED: { dot: "bg-[#6E56CF]", cls: "bg-[#F5F3FF] text-[#553CC9]" },
    REQUIRES_INFORMATION: { dot: "bg-[#BF4800]", cls: "bg-[#FFF4EC] text-[#9A3A00]" },
    FAILED: { dot: "bg-[#D70015]", cls: "bg-[#FFF1F2] text-[#B40012]" },
  };
  const info = styles[status] || { dot: "bg-[#86868B]", cls: "bg-[#F5F5F7] text-[#6E6E73]" };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium tracking-tight ${info.cls}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${info.dot}`} />
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function SourceModeBadge({ mode }: { mode: string }) {
  const styles: Record<string, { label: string; cls: string }> = {
    test_api: {
      label: "test_api",
      cls: "bg-[#ECFDF3] text-[#006B24]",
    },
    simulated_fixture: {
      label: "simulated_fixture",
      cls: "bg-[#F0F7FF] text-[#005BB5]",
    },
    synthetic_database: {
      label: "synthetic_database",
      cls: "bg-[#F5F5F7] text-[#515154]",
    },
    untrusted_receipt: {
      label: "untrusted_receipt",
      cls: "bg-[#FFF4EC] text-[#9A3A00]",
    },
  };
  const info = styles[mode] || {
    label: mode,
    cls: "bg-[#F5F5F7] text-[#515154]",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-[10px] font-medium tracking-tight ${info.cls}`}
    >
      {info.label}
    </span>
  );
}

export function formatRupees(paise: number | null | undefined, currency = "INR"): string {
  if (paise == null) return "—";
  const amount = (paise / 100).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return currency === "INR" ? `₹${amount}` : `${currency} ${amount}`;
}
