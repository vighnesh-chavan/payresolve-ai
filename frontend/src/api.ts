import type { DashboardData, InvestigationDetail, ScenarioItem } from "./types";

const TOKEN_STORAGE_KEY = "payresolve_demo_token";
const DEFAULT_TOKEN = "payresolve-demo-2026";

export function getDemoToken(): string {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || DEFAULT_TOKEN;
}

export function setDemoToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token.trim() || DEFAULT_TOKEN);
}

async function apiFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  headers.set("X-Demo-Token", getDemoToken());
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export async function fetchDashboard(): Promise<DashboardData> {
  return apiFetch<DashboardData>("/api/dashboard");
}

let scenariosCache: ScenarioItem[] | null = null;
let scenariosInFlight: Promise<ScenarioItem[]> | null = null;

export function getCachedScenarios(): ScenarioItem[] | null {
  return scenariosCache;
}

export async function fetchScenarios(options?: { force?: boolean }): Promise<ScenarioItem[]> {
  if (!options?.force && scenariosInFlight) {
    return scenariosInFlight;
  }
  const req = apiFetch<{ scenarios: ScenarioItem[] }>("/api/scenarios")
    .then((data) => {
      scenariosCache = data.scenarios;
      return data.scenarios;
    })
    .finally(() => {
      scenariosInFlight = null;
    });
  scenariosInFlight = req;
  return req;
}

export async function generateScenario(payload: {
  dispute_type: string;
  amount_rupees: number;
  failure_cause?: string;
  customer_tone: string;
  receipt_style: string;
  extra_prompt: string;
}): Promise<ScenarioItem> {
  const data = await apiFetch<{ scenario: ScenarioItem }>("/api/scenarios/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (scenariosCache) {
    scenariosCache = [data.scenario, ...scenariosCache.filter((s) => s.id !== data.scenario.id)];
  }
  return data.scenario;
}

export async function createInvestigation(form: FormData): Promise<InvestigationDetail> {
  const data = await apiFetch<{ investigation: InvestigationDetail }>("/api/investigations", {
    method: "POST",
    body: form,
  });
  return data.investigation;
}

export async function startInvestigation(id: string): Promise<{ started: boolean; status: string }> {
  return apiFetch<{ started: boolean; status: string }>(`/api/investigations/${id}/start`, {
    method: "POST",
  });
}

export async function fetchInvestigation(id: string): Promise<InvestigationDetail> {
  const data = await apiFetch<{ investigation: InvestigationDetail }>(`/api/investigations/${id}`);
  return data.investigation;
}

export async function approveInvestigation(id: string, notes?: string): Promise<InvestigationDetail> {
  const data = await apiFetch<{ investigation: InvestigationDetail }>(`/api/investigations/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes: notes || null }),
  });
  return data.investigation;
}

export async function rejectInvestigation(id: string, notes?: string): Promise<InvestigationDetail> {
  const data = await apiFetch<{ investigation: InvestigationDetail }>(`/api/investigations/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes: notes || null }),
  });
  return data.investigation;
}

export async function escalateInvestigation(id: string, notes?: string): Promise<InvestigationDetail> {
  const data = await apiFetch<{ investigation: InvestigationDetail }>(`/api/investigations/${id}/escalate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes: notes || null }),
  });
  return data.investigation;
}

export async function resetDemoData(): Promise<void> {
  await apiFetch("/api/admin/reset", { method: "POST" });
}
