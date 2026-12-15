import type { Counts, Item, Opportunity } from "@/types";
import { readLocal, STORAGE_KEYS } from "@/lib/localState";

export const STATIC_MODE = import.meta.env.VITE_STATIC_API === "1";

type ItemsPayload = { ok: boolean; items: Item[]; counts: Counts };
type OpportunityPayload = {
  ok: boolean;
  items: Opportunity[];
  total: number;
  meta: unknown;
};

const cache = new Map<string, Promise<unknown>>();

export function clearStaticCache(): void {
  cache.clear();
}

function loadJson<T>(name: string): Promise<T> {
  let pending = cache.get(name);
  if (!pending) {
    const url = `${import.meta.env.BASE_URL}api/${name}`;
    pending = fetch(url, { headers: { Accept: "application/json" }, cache: "no-store" }).then(
      (res) => {
        if (!res.ok) throw new Error(`Statik məlumat tapılmadı: ${name} (${res.status})`);
        return res.json() as Promise<T>;
      },
    );
    pending.catch(() => cache.delete(name));
    cache.set(name, pending);
  }
  return pending as Promise<T>;
}

type LocalItem = Item & { first_seen?: string };

async function mergedItems(): Promise<LocalItem[]> {
  const data = await loadJson<ItemsPayload>("items.json");
  const stars = readLocal<Record<string, unknown>>(STORAGE_KEYS.stars, {});
  const statuses = readLocal<Record<string, string>>(STORAGE_KEYS.statuses, {});
  const reads = readLocal<Record<string, string>>(STORAGE_KEYS.reads, {});
  return (data.items || []).map((item) => ({
    ...item,
    star: stars[item.uid] ? "1" : "0",
    status: statuses[item.uid] || "",
    is_read: reads[item.uid] || "0",
  }));
}

async function staticItems(params: URLSearchParams): Promise<{
  ok: boolean;
  items: Item[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
  page: number;
  page_size: number;
  counts: Counts;
}> {
  const [rows, countsData] = await Promise.all([
    mergedItems(),
    loadJson<{ counts: Counts }>("counts.json").catch(() => ({ counts: {} as Counts })),
  ]);
  const archivedMap = readLocal<Record<string, boolean>>("panel2_archived_v1", {});
  const kind = params.get("kind") || "all";
  const q = (params.get("q") || "").toLowerCase();
  const hours = Number(params.get("hours") || 0);
  const onlyNew = params.get("new") === "true";
  const onlyStar = params.get("star") === "true";
  const onlyStatus = params.get("status") === "true";
  const onlyUnread = params.get("unread") === "true";
  const statusValue = (params.get("status_value") || "").toLowerCase();
  const company = (params.get("company") || "").toLowerCase();
  const location = (params.get("location") || "").toLowerCase();
  const source = params.get("source") || "";
  const deadline = params.get("deadline") || "";
  const dateFrom = params.get("date_from") || "";
  const dateTo = params.get("date_to") || "";
  const archived = params.get("archived") === "true";
  const includeClosed = params.get("include_closed") === "true";
  const sort = params.get("sort") || "new";
  const diversify = params.get("diversify") !== "false";
  const limit = Number(params.get("limit") || 100);
  const offset = Number(params.get("offset") || 0);
  const since = hours ? Math.floor(Date.now() / 1000) - hours * 3600 : 0;
  const today = new Date().toISOString().slice(0, 10);
  const deadlineLimit =
    deadline === "7" || deadline === "30"
      ? new Date(Date.now() + Number(deadline) * 86400000).toISOString().slice(0, 10)
      : "";

  const filtered = rows.filter((it) => {
    if (it.hidden && Number(it.hidden) === 1) return false;
    if (!includeClosed && it.closed && Number(it.closed) === 1) return false;
    const lowTitle = (it.title || "").toLowerCase();
    if (["axtarıram", "iş axtarıram", "işə ehtiyac"].some((w) => lowTitle.includes(w)))
      return false;
    if (kind !== "all" && it.kind !== kind) return false;
    if (since && it.published_ts && it.published_ts < since) return false;
    if (q) {
      const blob =
        `${it.title} ${it.company || ""} ${it.tags || ""} ${it.source || ""} ${it.description || ""}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    if (onlyNew && !it.is_new) return false;
    if (onlyStar && it.star !== "1") return false;
    if (onlyStatus && !it.status) return false;
    if (onlyUnread && it.is_read === "1") return false;
    if (company && (it.company || "").toLowerCase() !== company) return false;
    if (location && !(it.location || "").toLowerCase().includes(location)) return false;
    if (source && it.source !== source) return false;
    if (statusValue) {
      if (["none", "__none__", "null"].includes(statusValue)) {
        if (it.status) return false;
      } else if ((it.status || "").toLowerCase() !== statusValue) return false;
    }
    const dl = (it.deadline || "").slice(0, 10);
    if (deadline === "none" && dl) return false;
    if (deadline === "expired" && (!dl || dl >= today)) return false;
    if ((deadline === "7" || deadline === "30") && (!dl || dl < today || dl > deadlineLimit))
      return false;
    if (dateFrom && (!it.published || it.published.slice(0, 10) < dateFrom)) return false;
    if (dateTo && (!it.published || it.published.slice(0, 10) > dateTo)) return false;
    const isArchived = Boolean(archivedMap[it.uid]);
    if (archived !== isArchived) return false;
    return true;
  });
  filtered.sort((a, b) => {
    if (sort === "score") {
      return (b.score || 0) - (a.score || 0) || (b.published_ts || 0) - (a.published_ts || 0);
    }
    if (sort === "oldest") {
      return (a.published_ts || 0) - (b.published_ts || 0);
    }
    return (
      (b.published_ts || 0) - (a.published_ts || 0) ||
      String(b.first_seen || "").localeCompare(String(a.first_seen || ""))
    );
  });
  let ordered = filtered;
  if (diversify && sort !== "score" && (kind === "jobs_az" || kind === "jobs_remote")) {
    const buckets = new Map<string, Item[]>();
    for (const it of filtered) {
      const key = (it.company || it.source || "other").toLowerCase();
      const list = buckets.get(key) || [];
      list.push(it);
      buckets.set(key, list);
    }
    ordered = [];
    while ([...buckets.values()].some((list) => list.length)) {
      for (const list of buckets.values()) {
        const next = list.shift();
        if (next) ordered.push(next);
      }
    }
  }
  const total = ordered.length;
  const pageItems = ordered.slice(offset, offset + limit);
  const page = Math.floor(offset / Math.max(1, limit)) + 1;
  return {
    ok: true,
    items: pageItems,
    total,
    limit,
    offset,
    has_more: offset + pageItems.length < total,
    page,
    page_size: limit,
    counts: countsData.counts,
  };
}

async function staticFacets(params: URLSearchParams): Promise<{
  ok: boolean;
  companies: string[];
  locations: string[];
  sources: string[];
  statuses: string[];
}> {
  const rows = await mergedItems();
  const kind = params.get("kind") || "all";
  const q = (params.get("q") || "").toLowerCase();
  const hours = Number(params.get("hours") || 0);
  const since = hours ? Math.floor(Date.now() / 1000) - hours * 3600 : 0;
  const subset = rows.filter((it) => {
    if (kind !== "all" && it.kind !== kind) return false;
    if (since && it.published_ts && it.published_ts < since) return false;
    if (q) {
      const blob =
        `${it.title} ${it.company || ""} ${it.tags || ""} ${it.source || ""}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    return true;
  });
  const uniq = (values: string[]) =>
    [...new Set(values.map((v) => v.trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  return {
    ok: true,
    companies: uniq(subset.map((it) => it.company || "")),
    locations: uniq(subset.map((it) => it.location || "")),
    sources: uniq(subset.map((it) => it.source || "")),
    statuses: ["preparing", "cv", "reply", "interview", "offer", "no"],
  };
}

async function staticOpportunities(
  params: URLSearchParams,
): Promise<{ ok: boolean; items: Opportunity[]; total: number; meta: unknown }> {
  const kind = params.get("kind") || "";
  const [payload, meta] = await Promise.all([
    loadJson<OpportunityPayload>("opportunities.json"),
    loadJson<{ ok: boolean }>("meta.json").catch(() => null),
  ]);
  const items = (payload.items || []).filter((row) => !kind || row.kind === kind);
  return { ok: true, items, total: items.length, meta: meta ?? payload.meta };
}

async function staticCompanyStats(params: URLSearchParams) {
  const rows = (await mergedItems()).filter((it) => it.kind.startsWith("jobs"));
  const days = Math.max(7, Math.min(365, Number(params.get("days") || 90)));
  const sinceDate = new Date(Date.now() - days * 86400000).toISOString().slice(0, 10);
  const map = new Map<
    string,
    {
      name: string;
      source: string;
      total_jobs: number;
      recent_jobs: number;
      days: Set<string>;
      first_at: string;
      last_at: string;
      dailyMap: Map<string, number>;
      latest?: (typeof rows)[number];
    }
  >();
  const historyMap = new Map<string, number>();
  for (const row of rows) {
    const name = (row.company || row.source || "Naməlum").trim();
    const when = (row.published || "").slice(0, 10);
    const entry = map.get(name) || {
      name,
      source: row.source || "",
      total_jobs: 0,
      recent_jobs: 0,
      days: new Set<string>(),
      first_at: "",
      last_at: "",
      dailyMap: new Map<string, number>(),
    };
    entry.total_jobs += 1;
    if (when && when >= sinceDate) {
      entry.recent_jobs += 1;
      entry.days.add(when);
      entry.dailyMap.set(when, (entry.dailyMap.get(when) || 0) + 1);
      const key = `${when}|${name}`;
      historyMap.set(key, (historyMap.get(key) || 0) + 1);
      if (!entry.first_at || when < entry.first_at) entry.first_at = when;
      if (!entry.last_at || when > entry.last_at) entry.last_at = when;
    }
    if (!entry.latest || (row.published || "") > (entry.latest.published || "")) entry.latest = row;
    map.set(name, entry);
  }
  const companies = [...map.values()]
    .map((entry) => ({
      name: entry.name,
      source: entry.source,
      sector: "",
      city: "",
      total_jobs: entry.total_jobs,
      recent_jobs: entry.recent_jobs,
      active_days: entry.days.size,
      first_at: entry.first_at,
      last_at: entry.last_at,
      daily: [...entry.dailyMap.entries()]
        .map(([date, count]) => ({ date, count }))
        .sort((a, b) => b.date.localeCompare(a.date))
        .slice(0, 30),
    }))
    .sort((a, b) => b.total_jobs - a.total_jobs || a.name.localeCompare(b.name));
  const recentJobs = rows
    .filter((it) => (it.published || "").slice(0, 10) >= sinceDate)
    .sort((a, b) => (b.published_ts || 0) - (a.published_ts || 0))
    .slice(0, 120)
    .map((it) => ({
      uid: it.uid,
      title: it.title,
      company: it.company || it.source || "Naməlum",
      source: it.source || "",
      location: it.location || "",
      published: it.published || "",
      deadline: it.deadline || "",
      url: it.url || "",
    }));
  const history = [...historyMap.entries()]
    .map(([key, count]) => {
      const [date, company] = key.split("|");
      return { date, company, count };
    })
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 400);
  return {
    ok: true,
    generated_at: new Date().toISOString().slice(0, 16).replace("T", " "),
    days,
    since: sinceDate,
    total_companies: companies.length,
    total_jobs: rows.length,
    recent_total: companies.reduce((sum, row) => sum + row.recent_jobs, 0),
    companies,
    history,
    recent_jobs: recentJobs,
  };
}

function emptyProfile() {
  return {
    full_name: "",
    headline: "",
    skills: [],
    experience_years: 0,
    languages: [],
    remote_pref: "",
    location: "",
    min_salary: 0,
    updated_at: "",
  };
}

export async function staticRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (typeof window === "undefined") {
    throw new Error("Statik API yalnız brauzerdə işləyir");
  }
  const url = new URL(path, window.location.origin);
  const route = url.pathname.replace(/^.*\/api\//, "");
  const method = (init.method || "GET").toUpperCase();
  let result: unknown;

  if (route.startsWith("notifications/deadlines/") && route.endsWith("/dismiss")) {
    return { ok: true } as T;
  }
  if (/^items\/[^/]+\/snapshot$/.test(route)) {
    return { ok: false, snapshot: null } as T;
  }
  switch (route) {
    case "auth/status":
      result = { required: false, authenticated: true };
      break;
    case "auth/login":
      result = { ok: true, required: false };
      break;
    case "auth/logout":
      result = { ok: true };
      break;
    case "health":
      result = await loadJson("health.json");
      break;
    case "counts":
      result = await loadJson("counts.json");
      break;
    case "stats":
      result = await loadJson("stats.json");
      break;
    case "items":
      result = await staticItems(url.searchParams);
      break;
    case "items/facets":
      result = await staticFacets(url.searchParams);
      break;
    case "opportunities":
      result = await staticOpportunities(url.searchParams);
      break;
    case "opportunity-health":
      result = await loadJson("opportunity-health.json");
      break;
    case "meta":
      result = await loadJson("meta.json");
      break;
    case "deadline-report":
      result = { ok: true, total: 0, max_age_days: 30, stale: [], expired: [], missing_iso: [] };
      break;
    case "state":
      result =
        method === "POST" ? { ok: true, state: {}, items: [] } : { ok: true, state: {}, items: [] };
      break;
    case "status-history":
      result = await loadJson("status-history.json").catch(() => ({ ok: true, items: [] }));
      break;
    case "update":
      result = {
        ok: false,
        error: "Statik rejim: yuxarıdakı Yenilə düyməsi GitHub bulud yeniləməsini işə salır",
      };
      break;
    case "ai/status":
      result = { ok: true, available: false, model: "", models: [] };
      break;
    case "ai/analyze":
    case "ai/digest":
      result = { ok: false, text: "", error: "AI yalnız lokal proqramda işləyir" };
      break;
    case "profile":
      result =
        method === "DELETE"
          ? { ok: true, profile: emptyProfile() }
          : { ok: true, profile: { ...emptyProfile(), ...readLocal("panel2_profile_v1", {}) } };
      break;
    case "recommendations":
      result = { ok: true, has_profile: false, items: [], profile: emptyProfile() };
      break;
    case "notes":
      result = { ok: true, items: [] };
      break;
    case "settings/notifications":
      result = { ok: true, keywords: [], path: "" };
      break;
    case "saved-searches":
      result = { ok: true, items: [] };
      break;
    case "companies":
      result = { ok: true, total: 0, open_jobs: 0, items: [] };
      break;
    case "manual-watch":
      result = { ok: true, total: 0, items: [] };
      break;
    case "companies/stats":
      result = await staticCompanyStats(url.searchParams);
      break;
    case "reminders":
      result = { ok: true, items: [] };
      break;
    case "applications/summary":
      result = {
        ok: true,
        starred: 0,
        applied: 0,
        by_status: {},
        response_rate: 0,
        entries: [],
        notes: { total: 0, top: [] },
        reminders: { total: 0, open: 0, overdue: 0, today: 0 },
      };
      break;
    case "sources":
      result = { ok: true, total: 0, items: [] };
      break;
    case "notifications/deadlines":
      result = { ok: true, total: 0, items: [] };
      break;
    case "sources/health":
      result = {
        ok: true,
        generated_at: "",
        total: 0,
        healthy: 0,
        failing: 0,
        vacancy_total: 0,
        news_total: 0,
        vacancy: [],
        news: [],
        items: [],
      };
      break;
    case "recommendations/rules":
      result = { ok: true, items: [], total: 0, needs_settings: true, has_rules: false };
      break;
    case "daily-summary":
      result = {
        ok: true,
        generated_at: new Date().toISOString().slice(0, 16).replace("T", " "),
        date: new Date().toISOString().slice(0, 10),
        new_today: 0,
        top_companies: [],
        upcoming_deadlines: [],
        top_boosted: [],
        boost_keywords: [],
        source_errors: [],
        source_error_count: 0,
      };
      break;
    case "rates":
      result = {
        ok: true,
        available: false,
        base: "AZN",
        source: "Azərbaycan Respublikası Mərkəzi Bankı",
        source_url: "https://www.cbar.az",
        date: "",
        updated_at: "",
        stale: true,
        error: "Statik rejimdə CBAR məzənnələri yalnız lokal proqramda mövcuddur",
        items: [],
      };
      break;
    case "system/info":
      result = {
        app: "panel-app",
        version: "0.2.0",
        python: "",
        platform: "web",
        migration_version: 0,
        backup_dir: "",
        backups: [],
      };
      break;
    default:
      throw new Error(`Statik API: naməlum endpoint /api/${route}`);
  }
  return result as T;
}
