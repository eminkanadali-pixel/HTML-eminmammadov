<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import AppSidebar from "@/components/AppSidebar.vue";
import AppTopbar from "@/components/AppTopbar.vue";
import CommandPalette from "@/components/CommandPalette.vue";
import SyncSettings from "@/components/SyncSettings.vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import LoginView from "@/views/LoginView.vue";
import OpportunitiesView from "@/views/OpportunitiesView.vue";
import StarredView from "@/views/StarredView.vue";
import {
  ApiError,
  getAuthStatus,
  getCounts,
  getHealth,
  getState,
  logout,
  postState,
  runUpdate,
  type StarEntry,
} from "@/api/client";
import type { Counts, Health, Item, PaletteCommand } from "@/types";
import { formatDateLong } from "@/lib/dates";
import { readLocal, STORAGE_KEYS, writeLocal } from "@/lib/localState";
import { STATIC_MODE } from "@/api/static";
import { ensureAiStatus } from "@/composables/useAi";
import { bindSync, markSyncDirty, syncNow } from "@/composables/useSync";
import { useHashRoute } from "@/composables/useHashRoute";
import { useDensity, useTheme } from "@/composables/useUi";

const tabs = [
  { id: "home", label: "Ana", icon: "⌂" },
  { id: "all", label: "Bütün elanlar", icon: "🗂" },
  { id: "jobs_az", label: "İş · AZ", icon: "💼" },
  { id: "jobs_remote", label: "Remote", icon: "🌍" },
  { id: "news_az", label: "Xəbər · AZ", icon: "📰" },
  { id: "news_tech", label: "Texno", icon: "💻" },
  { id: "learning", label: "Öyrənmə", icon: "🎓" },
  { id: "places", label: "Məkanlar", icon: "📍" },
  { id: "abroad_jobs", label: "Xaricdə iş", icon: "✈️" },
  { id: "abroad_education", label: "Xaricdə təhsil", icon: "🏫" },
  { id: "applied", label: "Müraciət", icon: "📋" },
  { id: "starred", label: "Ulduzlar", icon: "⭐" },
];

const itemsKinds = new Set([
  "all",
  "jobs_az",
  "jobs_remote",
  "news_az",
  "news_tech",
  "learning",
  "places",
]);

const active = ref("home");
const search = ref("");
const counts = ref<Counts>({});
const health = ref<Health | null>(null);
const apiError = ref("");
const stars = ref<Record<string, StarEntry>>({});
const statuses = ref<Record<string, string>>({});
const reads = ref<Record<string, string>>({});
const dataVersion = ref(0);
const updating = ref(false);
const updateMsg = ref("");
const paletteOpen = ref(false);
const syncOpen = ref(false);
const authRequired = ref(false);
const authed = ref(true);
const authChecking = ref(true);
const topbar = ref<{ focusSearch: () => void } | null>(null);
const printedAt = ref(formatDateLong(new Date()));

const { isLight, init: initTheme, toggle: toggleTheme } = useTheme();
const { density, init: initDensity, toggle: toggleDensity } = useDensity();

useHashRoute(
  active,
  tabs.map((tab) => tab.id),
);

const starredIds = computed(() => new Set(Object.keys(stars.value)));
const readIds = computed(() => new Set(Object.keys(reads.value)));
const starList = computed(() => Object.values(stars.value));
const totalCount = computed(() => counts.value.all?.total ?? 0);

function titleFor(id: string): string {
  return tabs.find((tab) => tab.id === id)?.label || id;
}

function keyOf(item: StarEntry): string {
  return "uid" in item ? item.uid : item.id;
}

function loadStars() {
  stars.value = readLocal<Record<string, StarEntry>>(STORAGE_KEYS.stars, {});
}

function loadLocalMarks() {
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

async function syncState() {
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
}

function applySyncedState(next: {
  stars: Record<string, StarEntry>;
  statuses: Record<string, string>;
  reads: Record<string, string>;
  prev: {
    stars: Record<string, StarEntry>;
    statuses: Record<string, string>;
    reads: Record<string, string>;
  };
}) {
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

const STATUS_ORDER = ["", "cv", "reply", "interview", "no"];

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
  loadMeta();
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

async function refresh() {
  if (updating.value) return;
  updating.value = true;
  updateMsg.value = "Yenilənir…";
  try {
    const result = await runUpdate();
    updateMsg.value = result.ok
      ? `Yeniləndi: ${result.finished || ""}`.trim()
      : `Xəta: ${result.error || "naməlum"}`;
    await loadMeta();
    dataVersion.value += 1;
  } catch (cause) {
    updateMsg.value = cause instanceof ApiError ? cause.message : "Yeniləmə alınmadı";
  } finally {
    updating.value = false;
    setTimeout(() => {
      updateMsg.value = "";
    }, 7000);
  }
}

function go(tab: string) {
  active.value = tab;
  search.value = "";
}

const commands = computed<PaletteCommand[]>(() => {
  const list: PaletteCommand[] = tabs.map((tab) => ({
    label: `${tab.icon} ${tab.label}`,
    action: () => go(tab.id),
  }));
  list.push(
    { label: "🔄 Yenilə", action: refresh },
    { label: "☀/🌙 Tema dəyiş", action: toggleTheme },
    {
      label: "🔎 Axtarışa fokus",
      action: () => nextTick(() => topbar.value?.focusSearch()),
    },
  );
  return list;
});

function runPalette(command: PaletteCommand) {
  paletteOpen.value = false;
  command.action();
}

function onKeydown(event: KeyboardEvent) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    paletteOpen.value = true;
    return;
  }
  const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase() || "";
  const typing = ["input", "textarea", "select"].includes(tag);
  if (!typing && !paletteOpen.value && event.key === "/") {
    event.preventDefault();
    topbar.value?.focusSearch();
  }
}

async function loadMeta() {
  try {
    const [countData, healthData] = await Promise.all([getCounts(), getHealth()]);
    counts.value = countData.counts;
    health.value = healthData;
    apiError.value = "";
  } catch (cause) {
    const message = cause instanceof ApiError ? cause.message : "API əlçatmaz";
    apiError.value = message;
    if (cause instanceof ApiError && cause.isAuth && authRequired.value) {
      authed.value = false;
    }
  }
}

async function bootstrap() {
  loadStars();
  loadLocalMarks();
  ensureAiStatus();
  await loadMeta();
  await syncState();
  void syncNow().catch(() => {});
}

async function init() {
  try {
    const status = await getAuthStatus();
    authRequired.value = status.required;
    authed.value = status.authenticated;
  } catch {
    authRequired.value = false;
    authed.value = true;
  } finally {
    authChecking.value = false;
  }
  if (authed.value) await bootstrap();
}

function onLoggedIn() {
  authed.value = true;
  apiError.value = "";
  bootstrap();
}

async function doLogout() {
  try {
    await logout();
  } catch {
    // cookie artıq etibarsızdır
  }
  authed.value = false;
}

onMounted(() => {
  initTheme();
  initDensity();
  printedAt.value = formatDateLong(new Date());
  document.addEventListener("keydown", onKeydown);
  init();
});

onUnmounted(() => {
  document.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <p v-if="authChecking" class="state boot">Yüklənir…</p>
  <LoginView v-else-if="authRequired && !authed" @done="onLoggedIn" />
  <div v-else class="app-shell">
    <div class="print-head">
      <b>Şəxsi Köməkçi 2.0 — {{ titleFor(active) }}</b>
      <small>{{ printedAt }} · {{ search ? "axtarış: " + search : "filtrsiz" }}</small>
    </div>

    <AppSidebar
      :tabs="tabs"
      :active="active"
      :counts="counts"
      :starred-count="starList.length"
      :status="health?.status"
      :generated-at="health?.generated_at"
      :static-mode="STATIC_MODE"
      @go="go"
      @sync-open="syncOpen = true"
    />

    <div class="content">
      <AppTopbar
        ref="topbar"
        :title="titleFor(active)"
        :subtitle="`${printedAt} · ${totalCount} qeyd`"
        :status="health?.status"
        :updating="updating"
        :is-light="isLight"
        :compact="density === 'compact'"
        :auth-required="authRequired"
        :search="search"
        @update:search="search = $event"
        @refresh="refresh"
        @theme="toggleTheme"
        @density="toggleDensity"
        @logout="doLogout"
        @sync="syncOpen = true"
      />

      <p v-if="apiError" class="banner error" role="alert">
        API xətası: {{ apiError }}. Backend `127.0.0.1:8780` ünvanında işləyirmi?
      </p>
      <p v-if="updateMsg" class="banner info" aria-live="polite">{{ updateMsg }}</p>

      <main class="main" role="main">
        <DashboardView
          v-if="active === 'home'"
          :counts="counts"
          :health="health"
          :data-version="dataVersion"
          @go="go"
        />
        <ItemsView
          v-else-if="itemsKinds.has(active)"
          :key="active + '-' + dataVersion"
          :kind="active"
          :title="titleFor(active)"
          :q="search"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
          @mark-all-read="markAllRead"
        />
        <ItemsView
          v-else-if="active === 'applied'"
          :key="'applied-' + dataVersion"
          kind="all"
          title="Müraciət"
          :q="search"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          status-only
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
          @mark-all-read="markAllRead"
        />
        <OpportunitiesView
          v-else-if="active === 'abroad_jobs'"
          :key="'abroad-jobs-' + dataVersion"
          kind="job"
          title="Xaricdə işlər"
          :q="search"
          :starred-ids="starredIds"
          @toggle-star="toggleStar"
        />
        <OpportunitiesView
          v-else-if="active === 'abroad_education'"
          :key="'abroad-education-' + dataVersion"
          kind="education"
          title="Xaricdə təhsil"
          :q="search"
          :starred-ids="starredIds"
          @toggle-star="toggleStar"
        />
        <StarredView
          v-else-if="active === 'starred'"
          :items="starList"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
        />
      </main>

      <footer>Rəsmi mənbələrə keçidlər · Şəxsi istifadə · Domen/hostinq yoxdur</footer>
    </div>

    <CommandPalette
      :open="paletteOpen"
      :commands="commands"
      @close="paletteOpen = false"
      @run="runPalette"
    />

    <SyncSettings :open="syncOpen" @close="syncOpen = false" />
  </div>
</template>
