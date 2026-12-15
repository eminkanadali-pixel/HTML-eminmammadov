import type { Counts, Health, Item, Opportunity } from "@/types";
import { ApiError, request, requestText } from "@/api/http";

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

export type ItemQuery = {
  hours?: number;
  onlyNew?: boolean;
  onlyUnread?: boolean;
  onlyStar?: boolean;
  statusOnly?: boolean;
  statusValue?: string;
  company?: string;
  location?: string;
  source?: string;
  deadline?: string;
  dateFrom?: string;
  dateTo?: string;
  archived?: boolean;
  includeClosed?: boolean;
  sort?: "new" | "score" | "oldest";
  diversify?: boolean;
  limit?: number;
  offset?: number;
};

export type ItemsPage = {
  ok: boolean;
  items: Item[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
  page: number;
  page_size: number;
};

export type ItemFacets = {
  ok: boolean;
  companies: string[];
  locations: string[];
  sources: string[];
  statuses: string[];
};

export function itemQueryParams(kind: string, q: string, opts: ItemQuery = {}): URLSearchParams {
  const params = new URLSearchParams({
    kind,
    q,
    limit: String(opts.limit ?? 200),
  });
  if (opts.hours) params.set("hours", String(opts.hours));
  if (opts.onlyNew) params.set("new", "true");
  if (opts.onlyUnread) params.set("unread", "true");
  if (opts.onlyStar) params.set("star", "true");
  if (opts.statusOnly) params.set("status", "true");
  if (opts.statusValue) params.set("status_value", opts.statusValue);
  if (opts.company) params.set("company", opts.company);
  if (opts.location) params.set("location", opts.location);
  if (opts.source) params.set("source", opts.source);
  if (opts.deadline) params.set("deadline", opts.deadline);
  if (opts.dateFrom) params.set("date_from", opts.dateFrom);
  if (opts.dateTo) params.set("date_to", opts.dateTo);
  if (opts.archived) params.set("archived", "true");
  if (opts.includeClosed) params.set("include_closed", "true");
  if (opts.sort && opts.sort !== "new") params.set("sort", opts.sort);
  if (opts.diversify === false) params.set("diversify", "false");
  if (opts.offset) params.set("offset", String(opts.offset));
  return params;
}

export async function getItems(kind: string, q = "", opts: ItemQuery = {}): Promise<Item[]> {
  const params = itemQueryParams(kind, q, opts);
  const data = await request<{ items: Item[] }>(`/api/items?${params}`);
  return data.items;
}

export async function getItemsPage(kind: string, q = "", opts: ItemQuery = {}): Promise<ItemsPage> {
  const params = itemQueryParams(kind, q, opts);
  return request<ItemsPage>(`/api/items?${params}`, { timeoutMs: 15_000 });
}

export type ItemSnapshot = {
  uid: string;
  title: string;
  kind: string;
  company: string;
  source: string;
  url: string;
  deadline: string;
  content_text: string;
  content_source: string;
  item: Item;
  fetched_at: string;
  updated_at: string;
};

export async function getItemSnapshot(
  uid: string,
): Promise<{ ok: boolean; snapshot: ItemSnapshot }> {
  return request(`/api/items/${encodeURIComponent(uid)}/snapshot`, { timeoutMs: 8_000 });
}

export async function saveItemSnapshot(
  uid: string,
  opts: { fetchContent?: boolean; refresh?: boolean } = {},
): Promise<{ ok: boolean; snapshot: ItemSnapshot }> {
  const params = new URLSearchParams();
  if (opts.fetchContent === false) params.set("fetch_content", "false");
  if (opts.refresh) params.set("refresh", "true");
  const suffix = params.toString() ? `?${params}` : "";
  return request(`/api/items/${encodeURIComponent(uid)}/snapshot${suffix}`, {
    method: "POST",
    timeoutMs: 15_000,
  });
}

export async function getItemFacets(kind: string, q = "", hours = 0): Promise<ItemFacets> {
  const params = new URLSearchParams({ kind, q, hours: String(hours) });
  return request<ItemFacets>(`/api/items/facets?${params}`, { timeoutMs: 10_000 });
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

export type NotificationSettings = {
  ok: boolean;
  keywords: string[];
  blacklist_keywords: string[];
  boost_keywords: string[];
  interest_keywords: string[];
  city: string;
  source_types: string[];
  path: string;
};

export async function getNotificationSettings(): Promise<NotificationSettings> {
  return request("/api/settings/notifications", { timeoutMs: 8_000 });
}

export async function saveNotificationSettings(
  keywords: string[],
  opts: {
    blacklistKeywords?: string[];
    boostKeywords?: string[];
    interestKeywords?: string[];
    city?: string;
    sourceTypes?: string[];
  } = {},
): Promise<NotificationSettings> {
  const body: Record<string, unknown> = { keywords };
  if (opts.blacklistKeywords !== undefined) body.blacklist_keywords = opts.blacklistKeywords;
  if (opts.boostKeywords !== undefined) body.boost_keywords = opts.boostKeywords;
  if (opts.interestKeywords !== undefined) body.interest_keywords = opts.interestKeywords;
  if (opts.city !== undefined) body.city = opts.city;
  if (opts.sourceTypes !== undefined) body.source_types = opts.sourceTypes;
  return request("/api/settings/notifications", {
    method: "PUT",
    body: JSON.stringify(body),
    timeoutMs: 8_000,
  });
}

export type RuleRecommendationsResponse = {
  ok: boolean;
  items: Item[];
  total: number;
  needs_settings: boolean;
  has_rules: boolean;
};

export async function getRuleRecommendations(limit = 8): Promise<RuleRecommendationsResponse> {
  return request(`/api/recommendations/rules?limit=${limit}`, { timeoutMs: 10_000 });
}

export type DailySummary = {
  ok: boolean;
  generated_at: string;
  date: string;
  new_today: number;
  top_companies: { company: string; count: number }[];
  upcoming_deadlines: {
    title: string;
    org: string;
    deadline: string;
    days_left: number;
    url: string;
    kind: string;
  }[];
  top_boosted: Item[];
  boost_keywords: string[];
  source_errors: { source: string; type: string; error: string; last_success: string }[];
  source_error_count: number;
};

export async function getDailySummary(): Promise<DailySummary> {
  return request("/api/daily-summary", { timeoutMs: 12_000 });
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

export type CompanyStat = {
  name: string;
  source: string;
  sector: string;
  city: string;
  total_jobs: number;
  recent_jobs: number;
  active_days: number;
  first_at: string;
  last_at: string;
  careers_url?: string;
  website?: string;
  daily: { date: string; count: number }[];
};

export type CompanyStatsResponse = {
  ok: boolean;
  generated_at: string;
  days: number;
  since: string;
  total_companies: number;
  total_jobs: number;
  recent_total: number;
  companies: CompanyStat[];
  history: { date: string; company: string; count: number }[];
  recent_jobs: {
    uid: string;
    title: string;
    company: string;
    source: string;
    location: string;
    published: string;
    deadline: string;
    url: string;
  }[];
};

export async function getCompanyStats(days = 90): Promise<CompanyStatsResponse> {
  return request<CompanyStatsResponse>(`/api/companies/stats?days=${days}`, {
    timeoutMs: 15_000,
  });
}

export type ManualWatchItem = {
  name: string;
  category: string;
  url: string;
  reason: string;
};

export async function getManualWatch(): Promise<{
  ok: boolean;
  total: number;
  items: ManualWatchItem[];
}> {
  return request("/api/manual-watch", { timeoutMs: 8_000 });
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

export type DeadlineAlert = {
  id: number;
  key: string;
  source_kind: string;
  uid: string;
  title: string;
  org: string;
  deadline: string;
  days_left: number;
  milestone: number;
  url: string;
  dismissed: boolean;
  created_at: string;
};

export async function getDeadlineAlerts(): Promise<{
  ok: boolean;
  total: number;
  items: DeadlineAlert[];
}> {
  return request("/api/notifications/deadlines", { timeoutMs: 8_000 });
}

export async function dismissDeadlineAlert(id: number): Promise<{ ok: boolean }> {
  return request(`/api/notifications/deadlines/${id}/dismiss`, {
    method: "POST",
    timeoutMs: 8_000,
  });
}

export async function getCalendarIcs(): Promise<string> {
  return requestText("/api/calendar.ics", { timeoutMs: 10_000 });
}

export async function getSources(
  limit = 20,
): Promise<{ ok: boolean; total: number; items: SourceStat[] }> {
  return request(`/api/sources?limit=${limit}`, { timeoutMs: 10_000 });
}

export type Rate = {
  code: string;
  name: string;
  nominal: number;
  value: number;
  date: string;
  updated_at: string;
};

export type RatesResponse = {
  ok: boolean;
  available: boolean;
  base: string;
  source: string;
  source_url: string;
  date: string;
  updated_at: string;
  stale: boolean;
  error: string;
  items: Rate[];
};

export async function getRates(): Promise<RatesResponse> {
  return request<RatesResponse>("/api/rates", { timeoutMs: 12_000 });
}

export type SourceHealthRow = {
  source: string;
  source_type: string;
  category?: string;
  source_url: string;
  active: boolean;
  status: string;
  enabled: boolean;
  last_run_at: string;
  last_success: string;
  last_error: string;
  last_error_at: string;
  error_count: number;
  new_items: number;
  items_found: number;
  http_status: number | null;
  duration_ms: number;
  interval_minutes: number;
  next_update: string;
};

export type SourceHealthResponse = {
  ok: boolean;
  generated_at: string;
  total: number;
  healthy: number;
  failing: number;
  vacancy_total: number;
  news_total: number;
  vacancy: SourceHealthRow[];
  news: SourceHealthRow[];
  items: SourceHealthRow[];
};

export async function getSourceHealth(): Promise<SourceHealthResponse> {
  return request<SourceHealthResponse>("/api/sources/health", { timeoutMs: 10_000 });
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
