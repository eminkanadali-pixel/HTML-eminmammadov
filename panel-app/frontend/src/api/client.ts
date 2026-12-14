import type { Counts, Health, Item, Opportunity } from "@/types";
import { ApiError, request } from "@/api/http";

export type StarEntry = Item | Opportunity;

export { ApiError };

export type AuthStatus = { required: boolean; authenticated: boolean };

export async function getAuthStatus(): Promise<AuthStatus> {
  return request<AuthStatus>("/api/auth/status");
}

export async function login(password: string): Promise<AuthStatus> {
  const res = await request<{ ok: boolean; required: boolean }>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ password }),
  });
  return { required: res.required, authenticated: true };
}

export async function logout(): Promise<void> {
  await request<{ ok: boolean }>("/api/auth/logout", { method: "POST" });
}

export async function getHealth(): Promise<Health> {
  return request<Health>("/api/health");
}

export async function getCounts(): Promise<{ counts: Counts; generated_at: string }> {
  return request("/api/counts");
}

export type StatRow = { d: string; kind: string; c: number };
export type RunRow = {
  id: number;
  started?: string;
  finished?: string;
  added?: number;
  total?: number;
};

export type StatusHistory = {
  id: number;
  uid: string;
  value: string;
  ts: string;
  title: string;
  company?: string;
  url?: string;
};

export async function getItems(
  kind: string,
  q = "",
  opts: {
    hours?: number;
    onlyNew?: boolean;
    statusOnly?: boolean;
    limit?: number;
    offset?: number;
  } = {},
): Promise<Item[]> {
  const params = new URLSearchParams({
    kind,
    q,
    limit: String(opts.limit ?? 200),
  });
  if (opts.hours) params.set("hours", String(opts.hours));
  if (opts.onlyNew) params.set("new", "true");
  if (opts.statusOnly) params.set("status", "true");
  if (opts.offset) params.set("offset", String(opts.offset));
  const data = await request<{ items: Item[] }>(`/api/items?${params}`);
  return data.items;
}

export type OpportunityHealth = {
  total: number;
  active: number;
  archived: number;
  expired: number;
  expiring_soon: number;
  verified: number;
  stale: number;
  last_checked: string;
};

export async function getStatusHistory(): Promise<StatusHistory[]> {
  const data = await request<{ items: StatusHistory[] }>("/api/status-history");
  return data.items;
}

export async function getOpportunityHealth(): Promise<OpportunityHealth> {
  return request("/api/opportunity-health");
}

export async function getStats(): Promise<{
  stats: StatRow[];
  counts: Counts;
  runs: RunRow[];
}> {
  return request("/api/stats");
}

export async function getOpportunities(kind: "job" | "education"): Promise<Opportunity[]> {
  const params = new URLSearchParams({ kind });
  const data = await request<{ items: Opportunity[] }>(`/api/opportunities?${params}`);
  return data.items;
}

export async function getState(): Promise<{
  state: Record<string, Record<string, string>>;
  items: StarEntry[];
}> {
  return request("/api/state");
}

export async function postState(
  uid: string,
  field: string,
  value: string,
  item?: StarEntry,
): Promise<void> {
  await request("/api/state", {
    method: "POST",
    body: JSON.stringify({ uid, field, value, item }),
  });
}

export async function runUpdate(): Promise<{
  ok: boolean;
  output?: string;
  error?: string;
  finished?: string;
}> {
  return request("/api/update", {
    method: "POST",
    headers: { "X-Panel-Action": "update" },
  });
}

export type AiStatus = {
  ok: boolean;
  available: boolean;
  model: string;
  models: string[];
  host?: string;
};

export type AiAnalyzePayload = {
  mode?: "summary" | "apply";
  kind?: string;
  title: string;
  company?: string;
  source?: string;
  location?: string;
  salary?: string;
  tags?: string;
  description?: string;
};

export type AiTextResult = {
  ok: boolean;
  text: string;
  model?: string;
  cached?: boolean;
  ts?: string;
  items?: number;
};

export async function getAiStatus(): Promise<AiStatus> {
  return request<AiStatus>("/api/ai/status", { timeoutMs: 6_000 });
}

export async function aiAnalyze(payload: AiAnalyzePayload): Promise<AiTextResult> {
  return request<AiTextResult>("/api/ai/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
    timeoutMs: 120_000,
  });
}

export async function aiDigest(hours = 24): Promise<AiTextResult> {
  return request<AiTextResult>("/api/ai/digest", {
    method: "POST",
    body: JSON.stringify({ hours, kind: "all" }),
    timeoutMs: 120_000,
  });
}
