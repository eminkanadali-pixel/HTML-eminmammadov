import { computed, ref } from "vue";
import { getState, postState, type StarEntry } from "@/api/client";
import type { Item } from "@/types";
import { readLocal, STORAGE_KEYS, writeLocal } from "@/lib/localState";
import { bindSync, markSyncDirty, syncNow } from "@/composables/useSync";

export const STATUS_ORDER = ["", "cv", "reply", "interview", "no"];

export function keyOf(item: StarEntry): string {
  return "uid" in item ? item.uid : item.id;
}

export type StateSnapshot = {
  stars: Record<string, StarEntry>;
  statuses: Record<string, string>;
  reads: Record<string, string>;
};

export function usePanelState(options: { onStatusChanged?: () => void } = {}) {
  const stars = ref<Record<string, StarEntry>>({});
  const statuses = ref<Record<string, string>>({});
  const reads = ref<Record<string, string>>({});
  const dataVersion = ref(0);

  const starredIds = computed(() => new Set(Object.keys(stars.value)));
  const readIds = computed(() => new Set(Object.keys(reads.value)));
  const starList = computed(() => Object.values(stars.value));

  function loadLocal() {
    stars.value = readLocal<Record<string, StarEntry>>(STORAGE_KEYS.stars, {});
    statuses.value = readLocal<Record<string, string>>(STORAGE_KEYS.statuses, {});
    reads.value = readLocal<Record<string, string>>(STORAGE_KEYS.reads, {});
  }

  function saveStars() {
    writeLocal(STORAGE_KEYS.stars, stars.value);
  }

  function saveStatuses() {
    writeLocal(STORAGE_KEYS.statuses, statuses.value);
  }

  function saveReads() {
    writeLocal(STORAGE_KEYS.reads, reads.value);
  }

  async function syncServerState() {
    try {
      const server = await getState();
      const map: Record<string, StarEntry> = {};
      for (const item of server.items || []) {
        map[keyOf(item)] = item;
      }
      for (const [key, item] of Object.entries(stars.value)) {
        if (!map[key]) {
          map[key] = item;
          postState(key, "star", "1", item).catch(() => {});
        }
      }
      const localStatuses = readLocal<Record<string, string>>(STORAGE_KEYS.statuses, {});
      const localReads = readLocal<Record<string, string>>(STORAGE_KEYS.reads, {});
      const nextStatuses: Record<string, string> = { ...localStatuses };
      const nextReads: Record<string, string> = { ...localReads };
      for (const [uid, fields] of Object.entries(server.state || {})) {
        if (fields.status) nextStatuses[uid] = fields.status;
        else delete nextStatuses[uid];
        if (fields.read === "1") nextReads[uid] = "1";
        else delete nextReads[uid];
      }
      statuses.value = nextStatuses;
      reads.value = nextReads;
      saveStatuses();
      saveReads();
      stars.value = map;
      saveStars();
    } catch {
      // API əlçatmazsa lokal ulduzlar qalır
    }
    void syncNow().catch(() => {});
  }

  function applySyncedState(next: StateSnapshot & { prev: StateSnapshot }) {
    stars.value = next.stars;
    statuses.value = next.statuses;
    reads.value = next.reads;
    saveStars();
    saveStatuses();
    saveReads();
    for (const [uid, value] of Object.entries(next.statuses)) {
      if (next.prev.statuses[uid] !== value) postState(uid, "status", value).catch(() => {});
    }
    for (const uid of Object.keys(next.prev.statuses)) {
      if (!(uid in next.statuses)) postState(uid, "status", "").catch(() => {});
    }
    for (const uid of Object.keys(next.reads)) {
      if (next.prev.reads[uid] !== next.reads[uid]) postState(uid, "read", "1").catch(() => {});
    }
    for (const uid of Object.keys(next.prev.reads)) {
      if (!(uid in next.reads)) postState(uid, "read", "0").catch(() => {});
    }
    for (const [uid, item] of Object.entries(next.stars)) {
      if (!(uid in next.prev.stars)) postState(uid, "star", "1", item).catch(() => {});
    }
    for (const uid of Object.keys(next.prev.stars)) {
      if (!(uid in next.stars)) postState(uid, "star", "0").catch(() => {});
    }
    dataVersion.value += 1;
  }

  bindSync({ stars, statuses, reads, apply: applySyncedState });

  function toggleStar(item: StarEntry) {
    const key = keyOf(item);
    const on = !stars.value[key];
    if (on) stars.value[key] = item;
    else delete stars.value[key];
    stars.value = { ...stars.value };
    saveStars();
    markSyncDirty("stars", key);
    postState(key, "star", on ? "1" : "0", on ? item : undefined).catch(() => {});
  }

  function cycleStatus(item: Item) {
    const current = statuses.value[item.uid] || item.status || "";
    const next = STATUS_ORDER[(STATUS_ORDER.indexOf(current) + 1) % STATUS_ORDER.length];
    if (next) statuses.value = { ...statuses.value, [item.uid]: next };
    else {
      const copy = { ...statuses.value };
      delete copy[item.uid];
      statuses.value = copy;
    }
    saveStatuses();
    markSyncDirty("statuses", item.uid);
    postState(item.uid, "status", next, item).catch(() => {});
    dataVersion.value += 1;
    options.onStatusChanged?.();
  }

  function markRead(item: Item) {
    if (reads.value[item.uid]) return;
    reads.value = { ...reads.value, [item.uid]: "1" };
    saveReads();
    markSyncDirty("reads", item.uid);
    postState(item.uid, "read", "1").catch(() => {});
  }

  function markAllRead(items: Item[]) {
    const next = { ...reads.value };
    for (const item of items) {
      next[item.uid] = "1";
      markSyncDirty("reads", item.uid);
      postState(item.uid, "read", "1").catch(() => {});
    }
    reads.value = next;
    saveReads();
  }

  return {
    stars,
    statuses,
    reads,
    dataVersion,
    starredIds,
    readIds,
    starList,
    loadLocal,
    syncServerState,
    toggleStar,
    cycleStatus,
    markRead,
    markAllRead,
  };
}
