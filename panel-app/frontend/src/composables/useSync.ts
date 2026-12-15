import { reactive, type Ref } from "vue";
import type { StarEntry } from "@/api/client";
import { readLocal, STORAGE_KEYS, writeLocal } from "@/lib/localState";

const CONFIG_KEY = "panel2_sync_config_v1";
const META_KEY = "panel2_sync_meta_v1";
const LAST_KEY = "panel2_sync_last_v1";
const FILE_NAME = "panel-state.json";
const API_BASE = "https://api.github.com";

export type SyncConfig = { token: string; gistId: string };
export type StarSync = { ts: number; item: StarEntry | null };
export type ValueSync = { ts: number; value: string };
export type SyncPayload = {
  version: 1;
  updated: string;
  stars: Record<string, StarSync>;
  statuses: Record<string, ValueSync>;
  reads: Record<string, ValueSync>;
  archived?: Record<string, ValueSync>;
};
export type SyncMeta = {
  stars: Record<string, number>;
  statuses: Record<string, number>;
  reads: Record<string, number>;
  archived: Record<string, number>;
};

type SyncSnapshot = {
  stars: Record<string, StarEntry>;
  statuses: Record<string, string>;
  reads: Record<string, string>;
  archived: Record<string, boolean>;
};

type SyncBound = {
  stars: Ref<Record<string, StarEntry>>;
  statuses: Ref<Record<string, string>>;
  reads: Ref<Record<string, string>>;
  archived: Ref<Record<string, boolean>>;
  apply: (next: SyncSnapshot & { prev: SyncSnapshot }) => void;
};

export const syncState = reactive({
  configured: false,
  syncing: false,
  lastSync: "",
  error: "",
  gistId: "",
});

let bound: SyncBound | null = null;
let scheduled: ReturnType<typeof setTimeout> | null = null;
let poll: ReturnType<typeof setInterval> | null = null;
let inflight: Promise<void> | null = null;

function emptyPayload(): SyncPayload {
  return {
    version: 1,
    updated: new Date().toISOString(),
    stars: {},
    statuses: {},
    reads: {},
    archived: {},
  };
}

function normalizePayload(raw: Partial<SyncPayload> | null | undefined): SyncPayload {
  const src = raw && typeof raw === "object" ? raw : {};
  return {
    version: 1,
    updated: typeof src.updated === "string" ? src.updated : new Date().toISOString(),
    stars: src.stars && typeof src.stars === "object" ? src.stars : {},
    statuses: src.statuses && typeof src.statuses === "object" ? src.statuses : {},
    reads: src.reads && typeof src.reads === "object" ? src.reads : {},
    archived: src.archived && typeof src.archived === "object" ? src.archived : {},
  };
}

export function loadSyncMeta(): SyncMeta {
  const raw = readLocal<Partial<SyncMeta>>(META_KEY, {});
  return {
    stars: raw?.stars && typeof raw.stars === "object" ? raw.stars : {},
    statuses: raw?.statuses && typeof raw.statuses === "object" ? raw.statuses : {},
    reads: raw?.reads && typeof raw.reads === "object" ? raw.reads : {},
    archived: raw?.archived && typeof raw.archived === "object" ? raw.archived : {},
  };
}

function saveSyncMeta(meta: SyncMeta) {
  writeLocal(META_KEY, meta);
}

export function getSyncConfig(): SyncConfig | null {
  const cfg = readLocal<SyncConfig | null>(CONFIG_KEY, null);
  if (!cfg || typeof cfg.token !== "string" || !cfg.token.trim()) return null;
  return {
    token: cfg.token.trim(),
    gistId: typeof cfg.gistId === "string" ? cfg.gistId.trim() : "",
  };
}

function saveSyncConfig(cfg: SyncConfig) {
  writeLocal(CONFIG_KEY, cfg);
  refreshSyncState();
}

function refreshSyncState() {
  const cfg = getSyncConfig();
  syncState.configured = Boolean(cfg);
  syncState.gistId = cfg?.gistId || "";
}

async function ghFetch<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(init.headers as Record<string, string> | undefined),
    },
  });
  if (!res.ok) {
    let message = `GitHub xətası (${res.status})`;
    try {
      const body = (await res.json()) as { message?: string };
      if (body?.message) message = body.message;
    } catch {
      // JSON olmayan cavab
    }
    if (res.status === 401) message = "Token yanlışdır və ya etibarsızdır (401)";
    else if (res.status === 403) message = "İcazə yoxdur və ya limit aşıldı (403)";
    else if (res.status === 404) message = "Gist tapılmadı (404)";
    throw new Error(message);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function createSyncGist(token: string): Promise<string> {
  const data = await ghFetch<{ id: string }>("/gists", token, {
    method: "POST",
    body: JSON.stringify({
      description: "Şəxsi Köməkçi 2.0 — sinxronizasiya",
      public: false,
      files: { [FILE_NAME]: { content: JSON.stringify(emptyPayload()) } },
    }),
  });
  return data.id;
}

async function pullPayload(cfg: SyncConfig): Promise<SyncPayload> {
  const data = await ghFetch<{
    files?: Record<string, { content?: string; truncated?: boolean }>;
  }>(`/gists/${encodeURIComponent(cfg.gistId)}`, cfg.token);
  const file = data.files?.[FILE_NAME];
  if (!file?.content) return emptyPayload();
  if (file.truncated) throw new Error("Sinxron faylı çox böyükdür");
  try {
    return normalizePayload(JSON.parse(file.content) as Partial<SyncPayload>);
  } catch {
    return emptyPayload();
  }
}

async function pushPayload(cfg: SyncConfig, payload: SyncPayload): Promise<void> {
  await ghFetch(`/gists/${encodeURIComponent(cfg.gistId)}`, cfg.token, {
    method: "PATCH",
    body: JSON.stringify({ files: { [FILE_NAME]: { content: JSON.stringify(payload) } } }),
  });
}

function buildLocalPayload(): SyncPayload {
  if (!bound) throw new Error("Lokal vəziyyət bağlanmayıb");
  const meta = loadSyncMeta();
  const stars: Record<string, StarSync> = {};
  const statuses: Record<string, ValueSync> = {};
  const reads: Record<string, ValueSync> = {};
  const archived: Record<string, ValueSync> = {};

  for (const [uid, item] of Object.entries(bound.stars.value)) {
    stars[uid] = { ts: meta.stars[uid] || 1, item };
  }
  for (const [uid, ts] of Object.entries(meta.stars)) {
    if (!(uid in stars)) stars[uid] = { ts, item: null };
  }
  for (const [uid, value] of Object.entries(bound.statuses.value)) {
    statuses[uid] = { ts: meta.statuses[uid] || 1, value };
  }
  for (const [uid, ts] of Object.entries(meta.statuses)) {
    if (!(uid in statuses)) statuses[uid] = { ts, value: "" };
  }
  for (const uid of Object.keys(bound.reads.value)) {
    reads[uid] = { ts: meta.reads[uid] || 1, value: "1" };
  }
  for (const [uid, ts] of Object.entries(meta.reads)) {
    if (!(uid in reads)) reads[uid] = { ts, value: "" };
  }
  for (const uid of Object.keys(bound.archived.value)) {
    archived[uid] = { ts: meta.archived[uid] || 1, value: "1" };
  }
  for (const [uid, ts] of Object.entries(meta.archived)) {
    if (!(uid in archived)) archived[uid] = { ts, value: "" };
  }
  return { version: 1, updated: new Date().toISOString(), stars, statuses, reads, archived };
}

function mergeSection<T extends { ts: number }>(
  local: Record<string, T>,
  remote: Record<string, T>,
): Record<string, T> {
  const out: Record<string, T> = { ...remote };
  for (const [key, value] of Object.entries(local)) {
    const existing = out[key];
    if (!existing || value.ts >= existing.ts) out[key] = value;
  }
  const sorted: Record<string, T> = {};
  for (const key of Object.keys(out).sort()) sorted[key] = out[key];
  return sorted;
}

export function mergePayloads(local: SyncPayload, remote: SyncPayload): SyncPayload {
  return {
    version: 1,
    updated: new Date().toISOString(),
    stars: mergeSection(local.stars, remote.stars),
    statuses: mergeSection(local.statuses, remote.statuses),
    reads: mergeSection(local.reads, remote.reads),
    archived: mergeSection(local.archived || {}, remote.archived || {}),
  };
}

function mapsSignature(payload: SyncPayload): string {
  return JSON.stringify({
    stars: payload.stars,
    statuses: payload.statuses,
    reads: payload.reads,
    archived: payload.archived || {},
  });
}

function applyPayload(merged: SyncPayload) {
  if (!bound) return;
  const prev: SyncSnapshot = {
    stars: { ...bound.stars.value },
    statuses: { ...bound.statuses.value },
    reads: { ...bound.reads.value },
    archived: { ...bound.archived.value },
  };
  const next: SyncSnapshot = { stars: {}, statuses: {}, reads: {}, archived: {} };
  const meta: SyncMeta = { stars: {}, statuses: {}, reads: {}, archived: {} };

  for (const [uid, entry] of Object.entries(merged.stars)) {
    meta.stars[uid] = entry.ts;
    if (entry.item) next.stars[uid] = entry.item;
  }
  for (const [uid, entry] of Object.entries(merged.statuses)) {
    meta.statuses[uid] = entry.ts;
    if (entry.value) next.statuses[uid] = entry.value;
  }
  for (const [uid, entry] of Object.entries(merged.reads)) {
    meta.reads[uid] = entry.ts;
    if (entry.value === "1") next.reads[uid] = "1";
  }
  for (const [uid, entry] of Object.entries(merged.archived || {})) {
    meta.archived[uid] = entry.ts;
    if (entry.value === "1") next.archived[uid] = true;
  }
  saveSyncMeta(meta);
  bound.apply({ ...next, prev });
}

async function runSync(): Promise<void> {
  const cfg = getSyncConfig();
  if (!cfg || !bound) return;
  syncState.syncing = true;
  syncState.error = "";
  try {
    let config = cfg;
    if (!config.gistId) {
      const id = await createSyncGist(config.token);
      config = { ...config, gistId: id };
      saveSyncConfig(config);
    }
    const remote = await pullPayload(config);
    const local = buildLocalPayload();
    const merged = mergePayloads(local, remote);
    const remoteChanged = mapsSignature(merged) !== mapsSignature(remote);
    const localChanged = mapsSignature(merged) !== mapsSignature(local);
    if (localChanged) applyPayload(merged);
    if (remoteChanged) await pushPayload(config, merged);
    const last = new Date().toLocaleString("az-AZ", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
    syncState.lastSync = last;
    syncState.gistId = config.gistId;
    writeLocal(LAST_KEY, last);
  } catch (cause) {
    syncState.error = cause instanceof Error ? cause.message : "Sinxron xətası";
    throw cause instanceof Error ? cause : new Error(syncState.error);
  } finally {
    syncState.syncing = false;
  }
}

export async function syncNow(): Promise<void> {
  if (inflight) return inflight;
  inflight = runSync().finally(() => {
    inflight = null;
  });
  return inflight;
}

export function scheduleSync(delay = 1500) {
  if (!getSyncConfig() || !bound) return;
  if (scheduled) clearTimeout(scheduled);
  scheduled = setTimeout(() => {
    scheduled = null;
    void syncNow().catch(() => {});
  }, delay);
}

export function markSyncDirty(kind: keyof SyncMeta, uid: string) {
  const meta = loadSyncMeta();
  meta[kind][uid] = Date.now();
  saveSyncMeta(meta);
  scheduleSync();
}

export async function configureSync(token: string, gistId: string): Promise<void> {
  const cleanToken = token.trim();
  const cleanGist = gistId.trim();
  if (!cleanToken) throw new Error("GitHub token lazımdır");
  saveSyncConfig({ token: cleanToken, gistId: cleanGist });
  syncState.error = "";
  await syncNow();
}

export function disconnectSync() {
  writeLocal(CONFIG_KEY, null);
  syncState.configured = false;
  syncState.gistId = "";
  syncState.error = "";
  syncState.lastSync = "";
  if (scheduled) {
    clearTimeout(scheduled);
    scheduled = null;
  }
}

export function bindSync(state: SyncBound) {
  bound = state;
  refreshSyncState();
  syncState.lastSync = readLocal<string>(LAST_KEY, "");
  if (typeof window !== "undefined") {
    window.addEventListener("online", () => {
      void syncNow().catch(() => {});
    });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") void syncNow().catch(() => {});
    });
    if (poll) clearInterval(poll);
    poll = window.setInterval(() => {
      if (getSyncConfig() && document.visibilityState === "visible") {
        void syncNow().catch(() => {});
      }
    }, 60_000);
  }
}

export const SYNC_STORAGE_KEYS = {
  config: CONFIG_KEY,
  meta: META_KEY,
  last: LAST_KEY,
  ...STORAGE_KEYS,
} as const;
