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
    timeoutMs: 300_000,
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

export type Profile = {
  full_name: string;
  headline: string;
  skills: string[];
  experience_years: number;
  languages: string[];
  remote_pref: "" | "remote" | "hybrid" | "ofis";
  location: string;
  min_salary: number;
  updated_at?: string;
};

export type RecommendationsResult = {
  ok: boolean;
  has_profile: boolean;
  items: Item[];
  profile: Profile;
};

export type Note = {
  id: number;
  uid: string;
  body: string;
  kind: "note" | "interview" | "task" | "contact";
  created_at: string;
  updated_at: string;
};

export async function getProfile(): Promise<{ ok: boolean; profile: Profile }> {
  return request("/api/profile", { timeoutMs: 8_000 });
}

export async function saveProfile(payload: Profile): Promise<{ ok: boolean; profile: Profile }> {
  return request("/api/profile", {
    method: "PUT",
    body: JSON.stringify(payload),
    timeoutMs: 10_000,
  });
}

export async function getRecommendations(limit = 12): Promise<RecommendationsResult> {
  return request(`/api/recommendations?limit=${limit}`, { timeoutMs: 15_000 });
}

export async function getNotes(uid = ""): Promise<{ ok: boolean; items: Note[] }> {
  const suffix = uid ? `?uid=${encodeURIComponent(uid)}` : "";
  return request(`/api/notes${suffix}`, { timeoutMs: 8_000 });
}

export async function addNote(
  uid: string,
  body: string,
  kind: Note["kind"] = "note",
): Promise<{ ok: boolean; item: Note }> {
  return request("/api/notes", {
    method: "POST",
    body: JSON.stringify({ uid, body, kind }),
    timeoutMs: 8_000,
  });
}

export async function deleteNote(id: number): Promise<{ ok: boolean }> {
  return request(`/api/notes/${id}`, { method: "DELETE", timeoutMs: 8_000 });
}

export async function getNotificationSettings(): Promise<{
  ok: boolean;
  keywords: string[];
  path: string;
}> {
  return request("/api/settings/notifications", { timeoutMs: 8_000 });
}

export async function saveNotificationSettings(keywords: string[]): Promise<{
  ok: boolean;
  keywords: string[];
}> {
  return request("/api/settings/notifications", {
    method: "PUT",
    body: JSON.stringify({ keywords }),
    timeoutMs: 8_000,
  });
}

export type SavedSearch = {
  id: number;
  name: string;
  params: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export async function getSavedSearches(): Promise<{ ok: boolean; items: SavedSearch[] }> {
  return request("/api/saved-searches", { timeoutMs: 8_000 });
}

export async function saveSavedSearch(
  name: string,
  params: Record<string, unknown>,
): Promise<{ ok: boolean; item: SavedSearch }> {
  return request("/api/saved-searches", {
    method: "POST",
    body: JSON.stringify({ name, params }),
    timeoutMs: 8_000,
  });
}

export async function deleteSavedSearch(id: number): Promise<{ ok: boolean }> {
  return request(`/api/saved-searches/${id}`, { method: "DELETE", timeoutMs: 8_000 });
}

export type Company = {
  id: string;
  name: string;
  website: string;
  careers_url: string;
  sector: string;
  city: string;
  source: string;
  open_jobs: number;
  new_jobs: number;
  latest: string;
};

export async function getCompanies(): Promise<{
  ok: boolean;
  total: number;
  open_jobs: number;
  items: Company[];
}> {
  return request("/api/companies", { timeoutMs: 10_000 });
}

export type Reminder = {
  id: number;
  uid: string;
  title: string;
  due_at: string;
  done: boolean;
  created_at: string;
  updated_at: string;
};

export async function getReminders(
  includeDone = true,
): Promise<{ ok: boolean; items: Reminder[] }> {
  return request(`/api/reminders?include_done=${includeDone ? "true" : "false"}`, {
    timeoutMs: 8_000,
  });
}

export async function createReminder(payload: {
  title: string;
  due_at: string;
  uid?: string;
}): Promise<{ ok: boolean; item: Reminder }> {
  return request("/api/reminders", {
    method: "POST",
    body: JSON.stringify(payload),
    timeoutMs: 8_000,
  });
}

export async function updateReminder(
  id: number,
  payload: { title?: string; due_at?: string; done?: boolean },
): Promise<{ ok: boolean; item: Reminder }> {
  return request(`/api/reminders/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
    timeoutMs: 8_000,
  });
}

export async function deleteReminder(id: number): Promise<{ ok: boolean }> {
  return request(`/api/reminders/${id}`, { method: "DELETE", timeoutMs: 8_000 });
}

export type ApplicationsSummary = {
  ok: boolean;
  starred: number;
  applied: number;
  by_status: Record<string, number>;
  response_rate: number;
  entries: {
    uid: string;
    status: string;
    status_label: string;
    title: string;
    company: string;
    url: string;
    match_score: number;
  }[];
  notes: { total: number; top: { uid: string; count: number }[] };
  reminders: { total: number; open: number; overdue: number; today: number };
};

export async function getApplicationsSummary(): Promise<ApplicationsSummary> {
  return request("/api/applications/summary", { timeoutMs: 10_000 });
}

export type SourceStat = {
  source: string;
  kind: string;
  total: number;
  new: number;
  latest: string;
};

export async function getSources(
  limit = 20,
): Promise<{ ok: boolean; total: number; items: SourceStat[] }> {
  return request(`/api/sources?limit=${limit}`, { timeoutMs: 10_000 });
}

export type SystemInfo = {
  app: string;
  version: string;
  python: string;
  platform: string;
  migration_version: number;
  backup_dir: string;
  backups: { name: string; size_kb: number; created_at: string }[];
};

export async function getSystemInfo(): Promise<SystemInfo> {
  return request("/api/system/info", { timeoutMs: 8_000 });
}
