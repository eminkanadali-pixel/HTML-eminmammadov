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

function loadJson<T>(name: string): Promise<T> {
  let pending = cache.get(name);
  if (!pending) {
    const url = `${import.meta.env.BASE_URL}api/${name}`;
    pending = fetch(url, { headers: { Accept: "application/json" } }).then((res) => {
      if (!res.ok) throw new Error(`Statik məlumat tapılmadı: ${name} (${res.status})`);
      return res.json() as Promise<T>;
    });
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

async function staticItems(
  params: URLSearchParams,
): Promise<{ ok: boolean; items: Item[]; counts: Counts }> {
  const [rows, countsData] = await Promise.all([
    mergedItems(),
    loadJson<{ counts: Counts }>("counts.json").catch(() => ({ counts: {} as Counts })),
  ]);
  const kind = params.get("kind") || "all";
  const q = (params.get("q") || "").toLowerCase();
  const hours = Number(params.get("hours") || 0);
  const onlyNew = params.get("new") === "true";
  const onlyStar = params.get("star") === "true";
  const onlyStatus = params.get("status") === "true";
  const limit = Number(params.get("limit") || 100);
  const offset = Number(params.get("offset") || 0);
  const since = hours ? Math.floor(Date.now() / 1000) - hours * 3600 : 0;

  const filtered = rows.filter((it) => {
    if (kind !== "all" && it.kind !== kind) return false;
    if (since && it.published_ts && it.published_ts < since) return false;
    if (q) {
      const blob =
        `${it.title} ${it.company || ""} ${it.tags || ""} ${it.source || ""}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    if (onlyNew && !it.is_new) return false;
    if (onlyStar && it.star !== "1") return false;
    if (onlyStatus && !it.status) return false;
    return true;
  });
  filtered.sort(
    (a, b) =>
      (b.published_ts || 0) - (a.published_ts || 0) ||
      String(b.first_seen || "").localeCompare(String(a.first_seen || "")),
  );
  return { ok: true, items: filtered.slice(offset, offset + limit), counts: countsData.counts };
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
        error: "Statik rejim: məlumatlar avtomatik yenilənir (hər 2 saat)",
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
