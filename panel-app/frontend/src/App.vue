<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import DashboardView from "@/views/DashboardView.vue";
import ItemsView from "@/views/ItemsView.vue";
import OpportunitiesView from "@/views/OpportunitiesView.vue";
import StarredView from "@/views/StarredView.vue";
import { getCounts, getHealth } from "@/api/client";
import type { Counts, Health, Item, Opportunity } from "@/types";

type StarEntry = Item | Opportunity;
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

const starredIds = computed(() => new Set(Object.keys(stars.value)));
const starList = computed(() => Object.values(stars.value));

function titleFor(id: string): string {
  return tabs.find((t) => t.id === id)?.label || id;
}

function countFor(id: string): number {
  if (id === "starred") return starList.value.length;
  return counts.value[id]?.total ?? 0;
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

function toggleStar(item: StarEntry) {
  const key = "uid" in item ? item.uid : item.id;
  if (stars.value[key]) {
    delete stars.value[key];
  } else {
    stars.value[key] = item;
  }
  stars.value = { ...stars.value };
  saveStars();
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

    <main class="main">
      <DashboardView
        v-if="active === 'home'"
        :counts="counts"
        :health="health"
        @go="go"
      />
      <ItemsView
        v-else-if="itemsKinds.has(active)"
        :key="active"
        :kind="active"
        :title="titleFor(active)"
        :q="search"
        :starred-ids="starredIds"
        @toggle-star="toggleStar"
      />
      <OpportunitiesView
        v-else-if="active === 'abroad_jobs'"
        kind="job"
        title="Xaricdə işlər"
        :q="search"
        :starred-ids="starredIds"
        @toggle-star="toggleStar"
      />
      <OpportunitiesView
        v-else-if="active === 'abroad_education'"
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
