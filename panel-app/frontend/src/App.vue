<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import AppSidebar from "@/components/AppSidebar.vue";
import AppTopbar from "@/components/AppTopbar.vue";
import CommandPalette from "@/components/CommandPalette.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import ProfileModal from "@/components/ProfileModal.vue";
import ShortcutsModal from "@/components/ShortcutsModal.vue";
import SyncSettings from "@/components/SyncSettings.vue";
import ToastHost from "@/components/ToastHost.vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import LoginView from "@/views/LoginView.vue";

const OpportunitiesView = defineAsyncComponent(() => import("@/views/OpportunitiesView.vue"));
const StarredView = defineAsyncComponent(() => import("@/views/StarredView.vue"));
const KanbanView = defineAsyncComponent(() => import("@/views/KanbanView.vue"));
const CalendarView = defineAsyncComponent(() => import("@/views/CalendarView.vue"));
const SettingsView = defineAsyncComponent(() => import("@/views/SettingsView.vue"));
const CompaniesView = defineAsyncComponent(() => import("@/views/CompaniesView.vue"));
import type { Item, PaletteCommand } from "@/types";
import { formatDateLong } from "@/lib/dates";
import { DASHBOARD_SECTION_IDS, ITEM_KINDS, TABS as tabs, titleForTab } from "@/lib/tabs";
import { readHashQuery, writeHashQuery } from "@/lib/urlState";
import { STATIC_MODE, clearStaticCache } from "@/api/static";
import { ensureAiStatus } from "@/composables/useAi";
import { useAuth } from "@/composables/useAuth";
import { useMeta } from "@/composables/useMeta";
import { keyOf, usePanelState } from "@/composables/usePanelState";
import { useHashRoute } from "@/composables/useHashRoute";
import { useDensity, THEME_ACCENTS, useTheme } from "@/composables/useUi";
import { useSettings } from "@/composables/useSettings";
import { showToast } from "@/composables/useToast";

const itemsKinds = ITEM_KINDS;
const settings = useSettings();
settings.init();

const sidebarCollapsed = ref(false);
try {
  sidebarCollapsed.value = localStorage.getItem("panel2_sidebar_collapsed") === "1";
} catch {
  sidebarCollapsed.value = false;
}

const active = ref(window.location.hash ? "home" : settings.startTab.value || "home");
const search = ref(readHashQuery().get("q") || "");
const paletteOpen = ref(false);
const syncOpen = ref(false);
const profileOpen = ref(false);
const shortcutsOpen = ref(false);
const online = ref(typeof navigator === "undefined" ? true : navigator.onLine);
const topbar = ref<{ focusSearch: () => void } | null>(null);
const printedAt = ref(formatDateLong(new Date()));

const { authRequired, authed, authChecking, checkAuth, markLoggedIn, invalidate, doLogout } =
  useAuth();

const {
  counts,
  health,
  apiError,
  updating,
  updateMsg,
  loadMeta,
  refresh: refreshMeta,
} = useMeta({
  onAuthLost: invalidate,
});

const {
  statuses,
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
} = usePanelState({
  onStatusChanged: () => {
    void loadMeta();
  },
});

const { isLight, init: initTheme, toggle: toggleTheme, accent, setAccent } = useTheme();
const { density, init: initDensity, toggle: toggleDensity } = useDensity();

useHashRoute(
  active,
  tabs.map((tab) => tab.id),
);

const totalCount = computed(() => counts.value.all?.total ?? 0);
const sectionCount = DASHBOARD_SECTION_IDS.length;
const visibleStarList = computed(() =>
  starList.value.filter((item) => !archivedIds.value.has(keyOf(item))),
);

const RECENT_KEY = "panel2_recent_searches";
function loadRecent(): string[] {
  try {
    const raw = localStorage.getItem(RECENT_KEY);
    const parsed = raw ? (JSON.parse(raw) as unknown) : [];
    return Array.isArray(parsed)
      ? parsed.filter((item): item is string => typeof item === "string").slice(0, 5)
      : [];
  } catch {
    return [];
  }
}
const recentSearches = ref<string[]>(loadRecent());

function rememberSearch(term: string) {
  const clean = term.trim();
  if (clean.length < 2) return;
  recentSearches.value = [clean, ...recentSearches.value.filter((entry) => entry !== clean)].slice(
    0,
    5,
  );
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(recentSearches.value));
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

let searchTimer: ReturnType<typeof setTimeout> | null = null;
watch(search, (value) => {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    writeHashQuery({ q: value.trim() || undefined }, true);
    if (value.trim().length >= 2) rememberSearch(value);
  }, 220);
});

function titleFor(id: string): string {
  return titleForTab(id);
}

async function refresh() {
  if (STATIC_MODE) {
    const ok = await refreshMeta();
    if (ok) {
      clearStaticCache();
      window.location.reload();
    }
    return;
  }
  const changed = await refreshMeta();
  if (changed) dataVersion.value += 1;
}

function go(tab: string) {
  active.value = tab;
  search.value = "";
}

function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
  try {
    localStorage.setItem("panel2_sidebar_collapsed", sidebarCollapsed.value ? "1" : "0");
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

function cycleAccent() {
  const index = THEME_ACCENTS.indexOf(accent.value);
  setAccent(THEME_ACCENTS[(index + 1) % THEME_ACCENTS.length]);
}

function toggleAnimations() {
  settings.setAnimations(!settings.animations.value);
}

function syncHomePaused() {
  document.body.classList.toggle("home-paused", active.value !== "home" || document.hidden);
}
watch(active, syncHomePaused);

const commands = computed<PaletteCommand[]>(() => {
  const list: PaletteCommand[] = tabs.map((tab) => ({
    label: tab.label,
    action: () => go(tab.id),
  }));
  list.push(
    { label: "Məlumatı yenilə", action: refresh },
    { label: "Tema dəyiş", action: toggleTheme },
    { label: "Vurğu rəngini dəyiş", action: cycleAccent },
    {
      label: settings.animations.value ? "Animasiyanı söndür" : "Animasiyanı aç",
      action: toggleAnimations,
    },
    { label: "Qısayollar siyahısı", action: () => (shortcutsOpen.value = true) },
    {
      label: "Axtarışa fokus",
      action: () => nextTick(() => topbar.value?.focusSearch()),
    },
  );
  for (const term of recentSearches.value) {
    list.push({
      label: `Son axtarış: ${term}`,
      action: () => {
        go("all");
        search.value = term;
      },
    });
  }
  return list;
});

function runPalette(command: PaletteCommand) {
  paletteOpen.value = false;
  command.action();
}

function paletteSearch(query: string) {
  go("all");
  search.value = query;
}

function onUrlChange() {
  const q = readHashQuery().get("q") || "";
  if (q !== search.value) search.value = q;
}

function onServiceWorkerUpdated() {
  showToast("Tətbiqin yeni versiyası hazırdır", {
    type: "info",
    duration: 0,
    action: { label: "Yenilə", run: () => window.location.reload() },
  });
}

function onOnline() {
  online.value = true;
  void syncServerState();
}
function onOffline() {
  online.value = false;
}

function onKeydown(event: KeyboardEvent) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    paletteOpen.value = true;
    return;
  }
  const target = event.target as HTMLElement | null;
  const tag = target?.tagName?.toLowerCase() || "";
  const typing =
    ["input", "textarea", "select"].includes(tag) || Boolean(target?.isContentEditable);
  if (event.key === "Escape") {
    if (shortcutsOpen.value) {
      event.preventDefault();
      shortcutsOpen.value = false;
      return;
    }
    if (profileOpen.value) {
      event.preventDefault();
      profileOpen.value = false;
      return;
    }
    if (syncOpen.value) {
      event.preventDefault();
      syncOpen.value = false;
      return;
    }
  }
  if (typing) return;
  if (paletteOpen.value) return;
  if (event.key === "/") {
    event.preventDefault();
    topbar.value?.focusSearch();
    return;
  }
  if (event.key === "?" && !event.ctrlKey && !event.metaKey && !event.altKey) {
    event.preventDefault();
    shortcutsOpen.value = true;
  }
}

function archiveItems(items: Item[]) {
  if (!items.length) return;
  setArchived(items, true);
  showToast(`${items.length} elan arxivləndi`, {
    type: "success",
    action: {
      label: "Geri qaytar",
      run: () => setArchived(items, false),
    },
  });
}

type BulkAction = {
  action: "star" | "read" | "archive" | "status";
  items: Item[];
  status?: string;
};

function onBulkAction(payload: BulkAction) {
  const { action, items } = payload;
  if (!items.length) return;
  if (action === "archive") {
    archiveItems(items);
    return;
  }
  if (action === "star") {
    const previous = items.map((item) => ({ item, on: starredIds.value.has(item.uid) }));
    for (const item of items) setStar(item, true);
    showToast(`${items.length} elan ulduzlandı`, {
      type: "success",
      action: {
        label: "Geri qaytar",
        run: () => {
          for (const entry of previous) setStar(entry.item, entry.on);
        },
      },
    });
    return;
  }
  if (action === "read") {
    const previous = items.map((item) => ({ item, on: readIds.value.has(item.uid) }));
    for (const item of items) setRead(item, true);
    showToast(`${items.length} elan oxunmuş kimi işarələndi`, {
      type: "success",
      action: {
        label: "Geri qaytar",
        run: () => {
          for (const entry of previous.filter((entry) => !entry.on)) setRead(entry.item, false);
        },
      },
    });
    return;
  }
  if (action === "status") {
    const next = payload.status || "";
    const previous = items.map((item) => ({
      item,
      value: statuses.value[item.uid] || item.status || "",
    }));
    for (const item of items) setStatus(item, next);
    showToast(`${items.length} elanın statusu dəyişdirildi`, {
      type: "success",
      action: {
        label: "Geri qaytar",
        run: () => {
          for (const entry of previous) setStatus(entry.item, entry.value);
        },
      },
    });
  }
}

async function bootstrap() {
  ensureAiStatus();
  loadLocal();
  await loadMeta();
  await syncServerState();
}

async function init() {
  if (await checkAuth()) await bootstrap();
}

function onLoggedIn() {
  markLoggedIn();
  apiError.value = "";
  void bootstrap();
}

function onProfileSaved() {
  profileOpen.value = false;
  dataVersion.value += 1;
  void loadMeta();
}

onMounted(() => {
  initTheme();
  initDensity();
  printedAt.value = formatDateLong(new Date());
  document.addEventListener("keydown", onKeydown);
  document.addEventListener("visibilitychange", syncHomePaused);
  window.addEventListener("popstate", onUrlChange);
  window.addEventListener("hashchange", onUrlChange);
  window.addEventListener("online", onOnline);
  window.addEventListener("offline", onOffline);
  window.addEventListener("panel:sw-updated", onServiceWorkerUpdated);
  syncHomePaused();
  void init();
});

onUnmounted(() => {
  document.removeEventListener("keydown", onKeydown);
  document.removeEventListener("visibilitychange", syncHomePaused);
  window.removeEventListener("popstate", onUrlChange);
  window.removeEventListener("hashchange", onUrlChange);
  window.removeEventListener("online", onOnline);
  window.removeEventListener("offline", onOffline);
  window.removeEventListener("panel:sw-updated", onServiceWorkerUpdated);
  if (searchTimer) clearTimeout(searchTimer);
});
</script>

<template>
  <p v-if="authChecking" class="state boot">Yüklənir…</p>
  <LoginView v-else-if="authRequired && !authed" @done="onLoggedIn" />
  <div v-else class="app-frame" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
    <a class="skip-link" href="#main-content">Əsas məzmuna keç</a>
    <div class="print-head">
      <b>Şəxsi Köməkçi 2.0 — {{ titleFor(active) }}</b>
      <small>{{ printedAt }} · {{ search ? "axtarış: " + search : "filtrsiz" }}</small>
    </div>

    <AppSidebar
      :tabs="tabs"
      :active="active"
      :counts="counts"
      :starred-count="visibleStarList.length"
      :status="health?.status"
      :generated-at="health?.generated_at"
      :static-mode="STATIC_MODE"
      :collapsed="sidebarCollapsed"
      @go="go"
      @sync-open="syncOpen = true"
      @toggle-collapse="toggleSidebar"
    />

    <div class="content">
      <AppTopbar
        ref="topbar"
        :title="titleFor(active)"
        :subtitle="`${printedAt} · ${totalCount} qeyd`"
        :status="health?.status"
        :health="health"
        :section-count="sectionCount"
        :updating="updating"
        :is-light="isLight"
        :compact="density === 'compact'"
        :animations="settings.animations.value"
        :auth-required="authRequired"
        :search="search"
        @update:search="search = $event"
        @refresh="refresh"
        @theme="toggleTheme"
        @density="toggleDensity"
        @motion-toggle="toggleAnimations"
        @logout="doLogout"
        @sync="syncOpen = true"
        @profile="profileOpen = true"
        @help="shortcutsOpen = true"
      />

      <p v-if="!online" class="banner info" role="status">
        Oflayn rejim — şəbəkə bağlantısı yoxdur, keşlənmiş məlumatlar göstərilir.
      </p>
      <p v-if="apiError" class="banner error" role="alert">
        API xətası: {{ apiError }}.
        <template v-if="!STATIC_MODE">Backend `127.0.0.1:8780` ünvanında işləyirmi?</template>
      </p>
      <p v-if="updateMsg" class="banner info" aria-live="polite">{{ updateMsg }}</p>

      <main id="main-content" class="main" role="main" tabindex="-1">
        <DashboardView
          v-if="active === 'home'"
          :counts="counts"
          :health="health"
          :data-version="dataVersion"
          @go="go"
          @profile="profileOpen = true"
        />
        <ItemsView
          v-else-if="itemsKinds.has(active)"
          :key="active"
          :kind="active"
          :title="titleFor(active)"
          :q="search"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          :archived-ids="archivedIds"
          :data-version="dataVersion"
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
          @mark-all-read="markAllRead"
          @set-status="setStatus"
          @archive="archiveItems"
          @bulk-action="onBulkAction"
          @search="search = $event"
        />
        <ItemsView
          v-else-if="active === 'applied'"
          :key="'applied'"
          kind="all"
          title="Müraciət"
          :q="search"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          :archived-ids="archivedIds"
          :data-version="dataVersion"
          status-only
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
          @mark-all-read="markAllRead"
          @set-status="setStatus"
          @archive="archiveItems"
          @bulk-action="onBulkAction"
          @search="search = $event"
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
          :items="visibleStarList"
          :starred-ids="starredIds"
          :statuses="statuses"
          :read-ids="readIds"
          @toggle-star="toggleStar"
          @cycle-status="cycleStatus"
          @mark-read="markRead"
        />
        <KanbanView
          v-else-if="active === 'kanban'"
          :star-list="visibleStarList"
          :starred-ids="starredIds"
          :statuses="statuses"
          :data-version="dataVersion"
          @set-status="setStatus"
          @toggle-star="toggleStar"
        />
        <CalendarView v-else-if="active === 'calendar'" :data-version="dataVersion" />
        <CompaniesView v-else-if="active === 'companies'" :data-version="dataVersion" />
        <SettingsView v-else-if="active === 'settings'" />
      </main>

      <footer>Rəsmi mənbələrə keçidlər · Şəxsi istifadə · Domen/hostinq yoxdur</footer>
    </div>

    <CommandPalette
      :open="paletteOpen"
      :commands="commands"
      @close="paletteOpen = false"
      @run="runPalette"
      @search="paletteSearch"
    />

    <SyncSettings :open="syncOpen" @close="syncOpen = false" />
    <ProfileModal :open="profileOpen" @close="profileOpen = false" @saved="onProfileSaved" />
    <ShortcutsModal :open="shortcutsOpen" @close="shortcutsOpen = false" />
    <ConfirmDialog />
    <ToastHost />
  </div>
</template>
