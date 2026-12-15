<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import AppSidebar from "@/components/AppSidebar.vue";
import AppTopbar from "@/components/AppTopbar.vue";
import CommandPalette from "@/components/CommandPalette.vue";
import SyncSettings from "@/components/SyncSettings.vue";
import ProfileModal from "@/components/ProfileModal.vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import LoginView from "@/views/LoginView.vue";
import OpportunitiesView from "@/views/OpportunitiesView.vue";
import StarredView from "@/views/StarredView.vue";
import type { PaletteCommand } from "@/types";
import { formatDateLong } from "@/lib/dates";
import { ITEM_KINDS, TABS as tabs, titleForTab } from "@/lib/tabs";
import { STATIC_MODE } from "@/api/static";
import { ensureAiStatus } from "@/composables/useAi";
import { useAuth } from "@/composables/useAuth";
import { useMeta } from "@/composables/useMeta";
import { usePanelState } from "@/composables/usePanelState";
import { useHashRoute } from "@/composables/useHashRoute";
import { useDensity, useTheme } from "@/composables/useUi";

const itemsKinds = ITEM_KINDS;

const active = ref("home");
const search = ref("");
const paletteOpen = ref(false);
const syncOpen = ref(false);
const profileOpen = ref(false);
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
  starList,
  loadLocal,
  syncServerState,
  toggleStar,
  cycleStatus,
  markRead,
  markAllRead,
} = usePanelState({
  onStatusChanged: () => {
    void loadMeta();
  },
});

const { isLight, init: initTheme, toggle: toggleTheme } = useTheme();
const { density, init: initDensity, toggle: toggleDensity } = useDensity();

useHashRoute(
  active,
  tabs.map((tab) => tab.id),
);

const totalCount = computed(() => counts.value.all?.total ?? 0);

function titleFor(id: string): string {
  return titleForTab(id);
}

async function refresh() {
  const changed = await refreshMeta();
  if (changed) dataVersion.value += 1;
}

function go(tab: string) {
  active.value = tab;
  search.value = "";
}

const commands = computed<PaletteCommand[]>(() => {
  const list: PaletteCommand[] = tabs.map((tab) => ({
    label: tab.label,
    action: () => go(tab.id),
  }));
  list.push(
    { label: "Məlumatı yenilə", action: refresh },
    { label: "Tema dəyiş", action: toggleTheme },
    {
      label: "Axtarışa fokus",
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
  void init();
});

onUnmounted(() => {
  document.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <p v-if="authChecking" class="state boot">Yüklənir…</p>
  <LoginView v-else-if="authRequired && !authed" @done="onLoggedIn" />
  <div v-else class="app-frame">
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
        @profile="profileOpen = true"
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
          @profile="profileOpen = true"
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
    <ProfileModal :open="profileOpen" @close="profileOpen = false" @saved="onProfileSaved" />
  </div>
</template>
