<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import OpportunitiesView from "@/views/OpportunitiesView.vue";
import StarredView from "@/views/StarredView.vue";
import {
  getCounts,
  getHealth,
  getState,
  postState,
  runUpdate,
  type StarEntry,
} from "@/api/client";
import type { Counts, Health } from "@/types";

const STORAGE_KEY = "panel2_stars_v1";

const tabs = [
  { id: "home", label: "Ana", icon: "⌂" },
  { id: "jobs_az", label: "İş · AZ", icon: "💼" },
  { id: "jobs_remote", label: "Remote", icon: "🌍" },
  { id: "news_az", label: "Xəbər · AZ", icon: "📰" },
  { id: "news_tech", label: "Texno", icon: "💻" },
  { id: "learning", label: "Öyrənmə", icon: "🎓" },
  { id: "places", label: "Məkanlar", icon: "📍" },
  { id: "abroad_jobs", label: "Xaricdə iş", icon: "✈️" },
  { id: "abroad_education", label: "Xaricdə təhsil", icon: "🏫" },
  { id: "starred", label: "Ulduzlar", icon: "⭐" },
];

const itemsKinds = new Set(["jobs_az", "jobs_remote", "news_az", "news_tech", "learning", "places"]);
const active = ref("home");
const search = ref("");
const counts = ref<Counts>({});
const health = ref<Health | null>(null);
const apiError = ref("");
const stars = ref<Record<string, StarEntry>>({});
const dataVersion = ref(0);
const updating = ref(false);
const updateMsg = ref("");

const starredIds = computed(() => new Set(Object.keys(stars.value)));
const starList = computed(() => Object.values(stars.value));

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
    setTimeout(() => { updateMsg.value = ""; }, 7000);
  }
}

function go(tab: string) {
  active.value = tab;
  search.value = "";
}

async function loadMeta() {
  try {
    const [c, h] = await Promise.all([getCounts(), getHealth()]);
    counts.value = c.counts;
    health.value = h;
    apiError.value = "";
  } catch (cause) {
    apiError.value = cause instanceof Error ? cause.message : "API əlçatmaz";
  }
}

onMounted(() => {
  loadStars();
  loadMeta();
  syncState();
});
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        <span class="logo">ŞK</span>
        <div>
          <b>Şəxsi Köməkçi 2.0</b>
          <small>Vue 3 + FastAPI · local</small>
        </div>
      </div>
      <div class="top-actions">
        <span class="status" :class="health?.status">{{ health?.status || "yüklənir" }}</span>
        <button class="refresh" :disabled="updating" @click="refresh">
          {{ updating ? "⏳" : "🔄" }} {{ updating ? "Yenilənir" : "Yenilə" }}
        </button>
        <input v-model="search" class="search" placeholder="Axtar… (başlıq, şirkət, ölkə)" />
      </div>
    </header>

    <nav class="tabs">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        class="tab"
        :class="{ on: active === tab.id }"
        @click="go(tab.id)"
      >
        <span>{{ tab.icon }}</span>
        {{ tab.label }}
        <small v-if="countFor(tab.id)">{{ countFor(tab.id) }}</small>
      </button>
    </nav>

    <p v-if="apiError" class="banner error">
      API xətası: {{ apiError }}. Backend `127.0.0.1:8780` ünvanında işləyirmi?
    </p>
    <p v-if="updateMsg" class="banner info">{{ updateMsg }}</p>

    <main class="main">
      <DashboardView
        v-if="active === 'home'"
        :counts="counts"
        :health="health"
        @go="go"
      />
      <ItemsView
        v-else-if="itemsKinds.has(active)"
        :key="active + '-' + dataVersion"
        :kind="active"
        :title="titleFor(active)"
        :q="search"
        :starred-ids="starredIds"
        @toggle-star="toggleStar"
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
        @toggle-star="toggleStar"
      />
    </main>

    <footer>
      Rəsmi mənbələrə keçidlər · Şəxsi istifadə · Domen/hostinq yoxdur
    </footer>
  </div>
</template>
