<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  getCompanies,
  getOpportunityHealth,
  getRecommendations,
  getStats,
  type Company,
  type OpportunityHealth,
  type RunRow,
  type StatRow,
} from "@/api/client";
import { formatDateLong } from "@/lib/dates";
import { readLocal, writeLocal } from "@/lib/localState";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";
import AnimatedNumber from "@/components/AnimatedNumber.vue";
import { aiState, ensureAiStatus, requestDigest } from "@/composables/useAi";
import type { Counts, Health, Item } from "@/types";

const DIGEST_KEY = "panel2_ai_digest_v1";

const props = defineProps<{ counts: Counts; health: Health | null; dataVersion: number }>();
const emit = defineEmits<{ (e: "go", tab: string): void; (e: "profile"): void }>();

const stats = ref<StatRow[]>([]);
const runs = ref<RunRow[]>([]);
const loading = ref(false);
const oppHealth = ref<OpportunityHealth | null>(null);
const digestText = ref("");
const digestTs = ref("");
const digestError = ref("");
const digestLoading = ref(false);
const recItems = ref<Item[]>([]);
const recHasProfile = ref(false);
const companies = ref<Company[]>([]);

const cards = [
  ["jobs_az", "İş · AZ", "briefcase"],
  ["jobs_remote", "Remote iş", "globe"],
  ["news_az", "Xəbər · AZ", "newspaper"],
  ["news_tech", "Texno", "cpu"],
  ["learning", "Öyrənmə", "graduation"],
  ["places", "Məkanlar", "pin"],
  ["abroad_jobs", "Xaricdə iş", "plane"],
  ["abroad_education", "Xaricdə təhsil", "school"],
] as const;

const byDate = computed(() => {
  const map = new Map<string, number>();
  for (const row of stats.value) {
    map.set(row.d, (map.get(row.d) || 0) + row.c);
  }
  return [...map.entries()].sort(([a], [b]) => a.localeCompare(b)).slice(-14);
});
const maxDay = computed(() => Math.max(1, ...byDate.value.map(([, n]) => n)));
const chartTotal = computed(() => byDate.value.reduce((sum, [, n]) => sum + n, 0));
const today = formatDateLong(new Date());

async function load() {
  loading.value = true;
  try {
    const [data, health] = await Promise.all([getStats(), getOpportunityHealth()]);
    stats.value = data.stats;
    runs.value = data.runs;
    oppHealth.value = health;
  } catch {
    stats.value = [];
    runs.value = [];
    oppHealth.value = null;
  } finally {
    loading.value = false;
  }
}

function loadSavedDigest() {
  const saved = readLocal<{ text?: string; ts?: string } | null>(DIGEST_KEY, null);
  if (saved?.text) {
    digestText.value = saved.text;
    digestTs.value = saved.ts || "";
  }
}

async function loadDigest() {
  digestLoading.value = true;
  digestError.value = "";
  try {
    const res = await requestDigest(24);
    digestText.value = res.text || "";
    digestTs.value = res.ts || "";
    writeLocal(DIGEST_KEY, { text: digestText.value, ts: digestTs.value });
  } catch (cause) {
    digestError.value = cause instanceof Error ? cause.message : "AI xətası";
  } finally {
    digestLoading.value = false;
  }
}

async function loadRecommendations() {
  try {
    const data = await getRecommendations(4);
    recHasProfile.value = Boolean(data.has_profile);
    recItems.value = data.items || [];
  } catch {
    recHasProfile.value = false;
    recItems.value = [];
  }
}

async function loadCompanies() {
  try {
    const data = await getCompanies();
    companies.value = data.items || [];
  } catch {
    companies.value = [];
  }
}

onMounted(() => {
  loadSavedDigest();
  ensureAiStatus();
  load();
  void loadRecommendations();
  void loadCompanies();
});
watch(
  () => props.dataVersion,
  () => {
    load();
    void loadRecommendations();
    void loadCompanies();
  },
);
</script>

<template>
  <section class="dashboard">
    <div class="hero">
      <div class="hero-main">
        <span class="eyebrow">Şəxsi Köməkçi 2.0</span>
        <h2>Bütün fürsətlər bir yerdə</h2>
        <p>
          Vakansiyalar, xaricdə iş və təhsil imkanları, xəbərlər — hamısı rəsmi mənbələrə keçidlə,
          bir panelde.
        </p>
        <div class="hero-actions">
          <button class="btn-primary" @click="emit('go', 'all')">
            <AppIcon name="layers" :size="16" />
            Bütün elanlar
          </button>
          <button class="btn-secondary" @click="emit('go', 'abroad_education')">
            <AppIcon name="school" :size="16" />
            Xaricdə təhsil
          </button>
          <button class="btn-secondary" @click="emit('go', 'starred')">
            <AppIcon name="star" :size="16" />
            Ulduzlar
          </button>
        </div>
        <div class="hero-meta">
          <span><AppIcon name="calendar" :size="13" /> {{ today }}</span>
          <span><AppIcon name="layers" :size="13" /> {{ counts.all?.total ?? 0 }} qeyd</span>
          <span><AppIcon name="link" :size="13" /> Rəsmi mənbələr</span>
        </div>
      </div>
      <div class="health" :class="health?.status">
        <b><AppIcon name="shield" :size="14" /> {{ health?.status || "yüklənir" }}</b>
        <span>DB: {{ health?.database || "—" }}</span>
        <span>Son data: {{ health?.generated_at || "—" }}</span>
        <span>İşlək bölmə: {{ cards.length }}</span>
      </div>
    </div>

    <div class="stat-grid">
      <button v-for="[key, label, icon] in cards" :key="key" class="stat" @click="emit('go', key)">
        <span class="stat-ico" aria-hidden="true"><AppIcon :name="icon" :size="22" /></span>
        <span class="stat-info">
          <b><AnimatedNumber :value="counts[key]?.total ?? 0" /></b>
          <small>{{ label }}</small>
        </span>
        <i class="stat-arrow" aria-hidden="true"><AppIcon name="arrowUpRight" :size="15" /></i>
      </button>
    </div>

    <div v-if="oppHealth" class="panel">
      <h3>Mənbə sağlamlığı</h3>
      <div class="mini-stats">
        <span
          ><b>{{ oppHealth.active }}</b> aktiv</span
        >
        <span
          ><b>{{ oppHealth.expiring_soon }}</b> 7 gündə bitir</span
        >
        <span
          ><b>{{ oppHealth.verified }}</b> təsdiqli</span
        >
        <span
          ><b>{{ oppHealth.stale }}</b> yenilənmə lazım</span
        >
        <span
          ><b>{{ oppHealth.expired }}</b> vaxtı keçmiş</span
        >
        <span
          ><b>{{ oppHealth.archived }}</b> arxiv</span
        >
      </div>
      <p class="note">Son yoxlama: {{ oppHealth.last_checked || "—" }}</p>
    </div>

    <div v-if="companies.length" class="panel companies-panel">
      <div class="panel-head">
        <h3><AppIcon name="briefcase" :size="16" /> Şirkət kataloqu</h3>
        <span class="count-pill">{{ companies.length }} şirkət</span>
      </div>
      <div class="company-grid">
        <a
          v-for="company in companies"
          :key="company.id"
          :href="safeUrl(company.website || company.careers_url)"
          target="_blank"
          rel="noopener noreferrer"
          class="company-card"
        >
          <span class="company-avatar">{{ company.name.slice(0, 2).toUpperCase() }}</span>
          <span class="company-main">
            <b>{{ company.name }}</b>
            <small>{{ company.sector }} · {{ company.open_jobs }} vakansiya</small>
          </span>
          <AppIcon name="arrowUpRight" :size="14" />
        </a>
      </div>
    </div>

    <div v-if="aiState.available" class="panel ai-panel">
      <div class="panel-head">
        <h3><AppIcon name="sparkles" :size="16" /> AI günlük xülasə</h3>
        <span class="count-pill">{{ aiState.model }}</span>
      </div>
      <p v-if="digestLoading" class="state">AI düşünür… (lokal model, 5–15 san)</p>
      <p v-else-if="digestError" class="state error">{{ digestError }}</p>
      <p v-else-if="digestText" class="ai-digest">{{ digestText }}</p>
      <p v-else class="note">Son 24 saatın elanlarını qısa xülasə etmək üçün düyməni basın.</p>
      <div class="ai-actions">
        <button class="btn-secondary" :disabled="digestLoading" @click="loadDigest">
          {{ digestLoading ? "Hazırlanır…" : digestText ? "Yenidən yarat" : "Xülasə yarat" }}
        </button>
        <span v-if="digestTs" class="note">Son xülasə: {{ digestTs }}</span>
      </div>
    </div>

    <div v-if="recHasProfile" class="panel rec-panel">
      <div class="panel-head">
        <h3><AppIcon name="sparkles" :size="16" /> Sənə uyğun vakansiyalar</h3>
        <span class="count-pill">{{ recItems.length }} nəticə</span>
      </div>
      <p v-if="!recItems.length" class="note">
        Hələ uyğun vakansiya tapılmadı — profildəki bacarıqları genişləndirin.
      </p>
      <div v-else class="rec-list">
        <a
          v-for="item in recItems"
          :key="item.uid"
          :href="safeUrl(item.url)"
          target="_blank"
          rel="noopener noreferrer"
          class="rec-item"
        >
          <span class="match-badge">{{ item.match_score ?? 0 }}%</span>
          <span class="rec-main">
            <b>{{ item.title }}</b>
            <small>{{ item.company || item.source }} · {{ item.location || "—" }}</small>
          </span>
          <AppIcon name="arrowUpRight" :size="15" />
        </a>
      </div>
      <div class="ai-actions">
        <button class="btn-secondary" @click="emit('profile')">
          <AppIcon name="user" :size="14" /> Profili redaktə et
        </button>
      </div>
    </div>

    <div class="dashboard-grid">
      <div class="panel">
        <div class="panel-head">
          <h3>Son 14 gün</h3>
          <span class="count-pill">{{ chartTotal }} yeni qeyd</span>
        </div>
        <p v-if="loading" class="state">Yüklənir…</p>
        <div v-else class="chart">
          <div v-for="[d, n] in byDate" :key="d" class="bar-wrap">
            <div
              class="bar"
              :style="{ height: Math.max(4, Math.round((n / maxDay) * 120)) + 'px' }"
            ></div>
            <b>{{ n }}</b>
            <small>{{ d.slice(5) }}</small>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <h3>Son yenilənmələr</h3>
        </div>
        <table class="runs">
          <thead>
            <tr>
              <th>Tarix</th>
              <th>Yeni</th>
              <th>Cəmi</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="run in runs" :key="run.id">
              <td>{{ run.finished || run.started || "—" }}</td>
              <td>{{ run.added ?? 0 }}</td>
              <td>{{ run.total ?? 0 }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="panel">
      <h3>Sürətli keçidlər</h3>
      <div class="quick-links">
        <button class="btn-primary" @click="emit('go', 'abroad_jobs')">
          <AppIcon name="plane" :size="16" /> Xaricdə işlər
        </button>
        <button class="btn-secondary" @click="emit('go', 'abroad_education')">
          <AppIcon name="school" :size="16" /> Xaricdə təhsil
        </button>
        <button class="btn-secondary" @click="emit('go', 'applied')">
          <AppIcon name="clipboard" :size="16" /> Müraciətlər
        </button>
        <button class="btn-secondary" @click="emit('go', 'starred')">
          <AppIcon name="star" :size="16" /> Ulduzlar
        </button>
      </div>
      <p class="note">
        Xaricdə iş və təhsil bölmələri rəsmi portal/proqram kataloqudur. Fərdi vakansiyalar yalnız
        hüquqi icazəli mənbələrdən əlavə olunacaq.
      </p>
    </div>
  </section>
</template>
