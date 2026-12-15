import { computed, ref } from "vue";
import { getState, postState, type StarEntry } from "@/api/client";
import type { Item } from "@/types";
import { readLocal, STORAGE_KEYS, writeLocal } from "@/lib/localState";
import { bindSync, markSyncDirty, syncNow } from "@/composables/useSync";
import { showToast } from "@/composables/useToast";

export const STATUS_ORDER = ["", "cv", "reply", "interview", "no", "preparing", "offer"];
const ARCHIVED_KEY = "panel2_archived_v1";

export function keyOf(item: StarEntry): string {
  return "uid" in item ? item.uid : item.id;
}

export type StateSnapshot = {
  stars: Record<string, StarEntry>;
  statuses: Record<string, string>;
  reads: Record<string, string>;
  archived: Record<string, boolean>;
};

export function usePanelState(options: { onStatusChanged?: () => void } = {}) {
  const stars = ref<Record<string, StarEntry>>({});
  const statuses = ref<Record<string, string>>({});
  const reads = ref<Record<string, string>>({});
  const archived = ref<Record<string, boolean>>({});
  const dataVersion = ref(0);

  const starredIds = computed(() => new Set(Object.keys(stars.value)));
  const readIds = computed(() => new Set(Object.keys(reads.value)));
  const archivedIds = computed(() => new Set(Object.keys(archived.value)));
  const starList = computed(() => Object.values(stars.value));

  function loadLocal() {
    stars.value = readLocal<Record<string, StarEntry>>(STORAGE_KEYS.stars, {});
    statuses.value = readLocal<Record<string, string>>(STORAGE_KEYS.statuses, {});
    reads.value = readLocal<Record<string, string>>(STORAGE_KEYS.reads, {});
    archived.value = readLocal<Record<string, boolean>>(ARCHIVED_KEY, {});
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
  function saveArchived() {
    writeLocal(ARCHIVED_KEY, archived.value);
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
      const localArchived = readLocal<Record<string, boolean>>(ARCHIVED_KEY, {});
      const nextStatuses: Record<string, string> = { ...localStatuses };
      const nextReads: Record<string, string> = { ...localReads };
      const nextArchived: Record<string, boolean> = { ...localArchived };
      const serverState = server.state || {};
      for (const [uid, fields] of Object.entries(serverState)) {
        if (fields.status) nextStatuses[uid] = fields.status;
        else delete nextStatuses[uid];
        if (fields.read === "1") nextReads[uid] = "1";
        else delete nextReads[uid];
        if (fields.archived === "1") nextArchived[uid] = true;
        else delete nextArchived[uid];
      }
      for (const uid of Object.keys(localArchived)) {
        if (serverState[uid]?.archived !== "1") nextArchived[uid] = true;
        if (!serverState[uid]?.archived) postState(uid, "archived", "1").catch(() => {});
      }
      statuses.value = nextStatuses;
      reads.value = nextReads;
      archived.value = nextArchived;
      saveStatuses();
      saveReads();
      saveArchived();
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
    archived.value = next.archived || {};
    saveStars();
    saveStatuses();
    saveReads();
    saveArchived();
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
    for (const uid of Object.keys(next.archived || {})) {
      if (!next.prev.archived?.[uid]) postState(uid, "archived", "1").catch(() => {});
    }
    for (const uid of Object.keys(next.prev.archived || {})) {
      if (!(uid in (next.archived || {}))) postState(uid, "archived", "0").catch(() => {});
    }
    dataVersion.value += 1;
  }

  bindSync({ stars, statuses, reads, archived, apply: applySyncedState });

  function restoreStar(key: string, previous: StarEntry | undefined) {
    const copy = { ...stars.value };
    if (previous) copy[key] = previous;
    else delete copy[key];
    stars.value = copy;
    saveStars();
    markSyncDirty("stars", key);
  }

  function setStar(item: StarEntry, on: boolean) {
    const key = keyOf(item);
    const previous = stars.value[key];
    if (on) stars.value = { ...stars.value, [key]: item };
    else {
      const copy = { ...stars.value };
      delete copy[key];
      stars.value = copy;
    }
    saveStars();
    markSyncDirty("stars", key);
    postState(key, "star", on ? "1" : "0", on ? item : undefined).catch(() => {
      restoreStar(key, previous);
      showToast("Ulduzlama serverə yazılmadı — geri qaytarıldı", { type: "error" });
    });
  }

  function toggleStar(item: StarEntry) {
    const key = keyOf(item);
    setStar(item, !stars.value[key]);
  }

  function restoreStatus(uid: string, previous: string | undefined) {
    const copy = { ...statuses.value };
    if (previous) copy[uid] = previous;
    else delete copy[uid];
    statuses.value = copy;
    saveStatuses();
    markSyncDirty("statuses", uid);
    dataVersion.value += 1;
    options.onStatusChanged?.();
  }

  function setStatus(item: Item, value: string) {
    const uid = item.uid;
    const previous = statuses.value[uid];
    if (value) statuses.value = { ...statuses.value, [uid]: value };
    else {
      const copy = { ...statuses.value };
      delete copy[uid];
      statuses.value = copy;
    }
    saveStatuses();
    markSyncDirty("statuses", uid);
    postState(uid, "status", value, item).catch(() => {
      restoreStatus(uid, previous);
      showToast("Status serverə yazılmadı — geri qaytarıldı", { type: "error" });
    });
    dataVersion.value += 1;
    options.onStatusChanged?.();
  }

  function cycleStatus(item: Item) {
    const current = statuses.value[item.uid] || item.status || "";
    const idx = STATUS_ORDER.indexOf(current);
    const next = STATUS_ORDER[(idx + 1) % STATUS_ORDER.length];
    setStatus(item, next);
  }

  function markRead(item: Item) {
    if (reads.value[item.uid]) return;
    reads.value = { ...reads.value, [item.uid]: "1" };
    saveReads();
    markSyncDirty("reads", item.uid);
    postState(item.uid, "read", "1").catch(() => {
      const copy = { ...reads.value };
      delete copy[item.uid];
      reads.value = copy;
      saveReads();
      markSyncDirty("reads", item.uid);
      showToast("Oxunmuş işarəsi serverə yazılmadı", { type: "error" });
    });
  }

  function setRead(item: Item, on: boolean) {
    const uid = item.uid;
    const previous = reads.value[uid];
    if (on) {
      if (reads.value[uid]) return;
      reads.value = { ...reads.value, [uid]: "1" };
    } else {
      const copy = { ...reads.value };
      delete copy[uid];
      reads.value = copy;
    }
    saveReads();
    markSyncDirty("reads", uid);
    postState(uid, "read", on ? "1" : "0").catch(() => {
      const copy = { ...reads.value };
      if (previous) copy[uid] = previous;
      else delete copy[uid];
      reads.value = copy;
      saveReads();
      markSyncDirty("reads", uid);
    });
  }

  function markAllRead(items: Item[]) {
    const previous = { ...reads.value };
    const next = { ...reads.value };
    for (const item of items) {
      next[item.uid] = "1";
      markSyncDirty("reads", item.uid);
      postState(item.uid, "read", "1").catch(() => {
        reads.value = previous;
        saveReads();
        showToast("Bəzi elanlar oxunmuş kimi işarələnmədi", { type: "error" });
      });
    }
    reads.value = next;
    saveReads();
  }

  function setArchived(items: Array<Item | StarEntry>, on: boolean) {
    const previous = { ...archived.value };
    const copy = { ...archived.value };
    for (const item of items) {
      const uid = "uid" in item ? item.uid : item.id;
      if (on) copy[uid] = true;
      else delete copy[uid];
      markSyncDirty("archived", uid);
      postState(uid, "archived", on ? "1" : "0").catch(() => {
        archived.value = previous;
        saveArchived();
        showToast("Arxiv serverə yazılmadı — geri qaytarıldı", { type: "error" });
      });
    }
    archived.value = copy;
    saveArchived();
  }

  return {
    stars,
    statuses,
    reads,
    archived,
    dataVersion,
    starredIds,
    readIds,
    archivedIds,
    starList,
    loadLocal,
    syncServerState,
    toggleStar,
    setStar,
    cycleStatus,
    setStatus,
    markRead,
    setRead,
    markAllRead,
    setArchived,
  };
}
