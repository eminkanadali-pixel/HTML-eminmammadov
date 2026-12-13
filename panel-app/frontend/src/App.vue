<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import OpportunitiesView from "@/views/OpportunitiesView.vue";
import LoginView from "@/views/LoginView.vue";
import StarredView from "@/views/StarredView.vue";
import {
  getAuthStatus,
  getCounts,
  getHealth,
  getState,
  logout,
  postState,
  runUpdate,
  type StarEntry,
} from "@/api/client";
import type { Counts, Health, Item } from "@/types";

const STORAGE_KEY = "panel2_stars_v1";
const THEME_KEY = "panel2_theme";
const DENSITY_KEY = "panel2_density";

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
const isLight = ref(false);
const density = ref<"comfortable" | "compact">("comfortable");
const printedAt = ref(new Date().toLocaleDateString("az-AZ"));
const searchEl = ref<HTMLInputElement | null>(null);
const paletteOpen = ref(false);
const paletteQ = ref("");
const paletteIndex = ref(0);
const paletteInput = ref<HTMLInputElement | null>(null);
const authRequired = ref(false);
const authed = ref(true);
const authChecking = ref(true);

const starredIds = computed(() => new Set(Object.keys(stars.value)));
const readIds = computed(() => new Set(Object.keys(reads.value)));
const starList = computed(() => Object.values(stars.value));
const totalCount = computed(() => counts.value.all?.total ?? 0);

function titleFor(id: string): string {
  return tabs.find((t) => t.id === id)?.label || id;
}

function countFor(id: string): number {
  if (id === "starred") return starList.value.length;
  return counts.value[id]?.total ?? 0;
}

function keyOf(item: StarEntry): string {
  return "uid" in item ? item.uid : item.id;
}

function loadStars() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    stars.value = raw ? (JSON.parse(raw) as Record<string, StarEntry>) : {};
  } catch {
    stars.value = {};
  }
}

function saveStars() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stars.value));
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
    const st: Record<string, string> = {};
    const rd: Record<string, string> = {};
    for (const [uid, fields] of Object.entries(server.state || {})) {
      if (fields.status) st[uid] = fields.status;
      if (fields.read === "1") rd[uid] = "1";
    }
    statuses.value = st;
    reads.value = rd;
    stars.value = map;
    saveStars();
  } catch {
    // API əlçatmazsa local ulduzlar qalır
  }
}

function toggleStar(item: StarEntry) {
  const key = keyOf(item);
  const on = !stars.value[key];
  if (on) {
    stars.value[key] = item;
  } else {
    delete stars.value[key];
  }
  stars.value = { ...stars.value };
  saveStars();
  postState(key, "star", on ? "1" : "0", on ? item : undefined).catch(() => {});
}

const STATUS_ORDER = ["", "cv", "reply", "interview", "no"];

function cycleStatus(item: Item) {
  const current = statuses.value[item.uid] || item.status || "";
  const next = STATUS_ORDER[(STATUS_ORDER.indexOf(current) + 1) % STATUS_ORDER.length];
  if (next) {
    statuses.value = { ...statuses.value, [item.uid]: next };
  } else {
    const copy = { ...statuses.value };
    delete copy[item.uid];
    statuses.value = copy;
  }
  postState(item.uid, "status", next, item).catch(() => {});
  dataVersion.value += 1;
  loadMeta();
}

function markRead(item: Item) {
  if (reads.value[item.uid]) return;
  reads.value = { ...reads.value, [item.uid]: "1" };
  postState(item.uid, "read", "1").catch(() => {});
}

function markAllRead(items: Item[]) {
  const next = { ...reads.value };
  for (const item of items) {
    next[item.uid] = "1";
    postState(item.uid, "read", "1").catch(() => {});
  }
  reads.value = next;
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
    updateMsg.value = cause instanceof Error ? cause.message : "Yeniləmə alınmadı";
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

function applyTheme() {
  document.body.classList.toggle("light", isLight.value);
  localStorage.setItem(THEME_KEY, isLight.value ? "light" : "dark");
}

function toggleTheme() {
  isLight.value = !isLight.value;
  applyTheme();
}

function applyDensity() {
  document.body.classList.toggle("compact", density.value === "compact");
  localStorage.setItem(DENSITY_KEY, density.value);
}

function toggleDensity() {
  density.value = density.value === "compact" ? "comfortable" : "compact";
  applyDensity();
}

function onKeydown(event: KeyboardEvent) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    openPalette();
    return;
  }
  const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase() || "";
  const typing = ["input", "textarea", "select"].includes(tag);
  if (!typing && !paletteOpen.value && event.key === "/") {
    event.preventDefault();
    searchEl.value?.focus();
    return;
  }
  if (paletteOpen.value) {
    if (event.key === "Escape") {
      paletteOpen.value = false;
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      paletteIndex.value = Math.min(paletteIndex.value + 1, paletteResults.value.length - 1);
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      paletteIndex.value = Math.max(paletteIndex.value - 1, 0);
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      const cmd = paletteResults.value[paletteIndex.value];
      if (cmd) runPalette(cmd);
      return;
    }
  }
  if (event.key === "Escape" && document.activeElement === searchEl.value) {
    searchEl.value?.blur();
  }
}

type Command = { label: string; action: () => void };
const paletteResults = computed<Command[]>(() => {
  const base: Command[] = tabs.map((t) => ({
    label: `${t.icon} ${t.label}`,
    action: () => go(t.id),
  }));
  base.push(
    { label: "🔄 Yenilə", action: refresh },
    { label: "☀/🌙 Tema dəyiş", action: toggleTheme },
    { label: "🔎 Axtarışa fokus", action: () => nextTick(() => searchEl.value?.focus()) },
  );
  const q = paletteQ.value.trim().toLowerCase();
  return q ? base.filter((c) => c.label.toLowerCase().includes(q)) : base;
});

function openPalette() {
  paletteOpen.value = true;
  paletteQ.value = "";
  paletteIndex.value = 0;
  nextTick(() => paletteInput.value?.focus());
}

function runPalette(cmd: Command) {
  paletteOpen.value = false;
  cmd.action();
}

async function loadMeta() {
  try {
    const [c, h] = await Promise.all([getCounts(), getHealth()]);
    counts.value = c.counts;
    health.value = h;
    apiError.value = "";
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "API əlçatmaz";
    apiError.value = message;
    if (message.includes("401") && authRequired.value) {
      authed.value = false;
    }
  }
}

async function bootstrap() {
  loadStars();
  await loadMeta();
  await syncState();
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
  isLight.value = localStorage.getItem(THEME_KEY) === "light";
  density.value = localStorage.getItem(DENSITY_KEY) === "compact" ? "compact" : "comfortable";
  printedAt.value = new Date().toLocaleDateString("az-AZ");
  applyTheme();
  applyDensity();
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
    <aside class="sidebar">
      <div class="brand">
        <span class="logo">ŞK</span>
        <div>
          <b>Şəxsi Köməkçi 2.0</b>
          <small>Karyera & monitorinq</small>
        </div>
      </div>

      <span class="sidebar-label">Bölmələr</span>
      <nav class="tabs" role="tablist" aria-label="Bölmələr">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          class="tab"
          role="tab"
          :aria-selected="active === tab.id"
          :class="{ on: active === tab.id }"
          @click="go(tab.id)"
        >
          <span aria-hidden="true">{{ tab.icon }}</span>
          {{ tab.label }}
          <small v-if="countFor(tab.id)">{{ countFor(tab.id) }}</small>
        </button>
      </nav>

      <div class="sidebar-foot">
        <span><b>Status:</b> {{ health?.status || "yüklənir" }}</span>
        <span><b>Data:</b> {{ health?.generated_at || "—" }}</span>
        <span>Lokal · parol qorunur</span>
      </div>
    </aside>

    <div class="content">
      <header class="topbar">
        <div class="topbar-title">
          <h1>{{ titleFor(active) }}</h1>
          <small>{{ printedAt }} · {{ totalCount }} qeyd</small>
        </div>

        <input
          ref="searchEl"
          v-model="search"
          class="search"
          placeholder="Axtar… (Ctrl+K, /)"
          aria-label="Elanlarda axtarış"
        />

        <div class="top-actions">
          <span class="status" :class="health?.status">{{ health?.status || "yüklənir" }}</span>
          <button class="refresh" :disabled="updating" @click="refresh" title="Məlumatı yenilə">
            <span aria-hidden="true">{{ updating ? "⏳" : "↻" }}</span>
            <span class="refresh-label">{{ updating ? "Yenilənir" : "Yenilə" }}</span>
          </button>
          <button
            class="refresh"
            @click="toggleTheme"
            :title="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
            :aria-label="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
          >
            {{ isLight ? "🌙" : "☀" }}
          </button>
          <button
            class="refresh"
            @click="toggleDensity"
            :title="density === 'compact' ? 'Geniş rejim' : 'Sıx rejim'"
            :aria-label="density === 'compact' ? 'Geniş rejim' : 'Sıx rejim'"
            :aria-pressed="density === 'compact'"
          >
            {{ density === "compact" ? "▤" : "▥" }}
          </button>
          <button
            v-if="authRequired"
            class="refresh"
            @click="doLogout"
            title="Çıxış"
            aria-label="Çıxış"
          >
            ⎋
          </button>
        </div>
      </header>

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

    <div v-if="paletteOpen" class="palette-backdrop" @click.self="paletteOpen = false">
      <div class="palette-box">
        <input
          ref="paletteInput"
          v-model="paletteQ"
          class="palette-input"
          placeholder="Əmr və ya bölmə axtar…"
          @input="paletteIndex = 0"
        />
        <button
          v-for="(cmd, i) in paletteResults"
          :key="cmd.label"
          class="palette-item"
          :class="{ on: i === paletteIndex }"
          @mouseenter="paletteIndex = i"
          @click="runPalette(cmd)"
        >
          {{ cmd.label }}
        </button>
        <div class="palette-hint">
          <span>↑↓ seç</span><span>Enter aç</span><span>Esc bağla</span>
        </div>
      </div>
    </div>
  </div>
</template>
