<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  getCompanies,
  getOpportunityHealth,
  getOpportunities,
  getRecommendations,
  getSources,
  getStats,
  type Company,
  type OpportunityHealth,
  type RunRow,
  type SourceStat,
  type StatRow,
} from "@/api/client";
import { formatDateLong } from "@/lib/dates";
import { itemDeadlineInfo } from "@/lib/dates";
import { readLocal, writeLocal } from "@/lib/localState";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";
import AnimatedNumber from "@/components/AnimatedNumber.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import SparklineChart from "@/components/dashboard/SparklineChart.vue";
import DonutChart from "@/components/dashboard/DonutChart.vue";
import TodayFocusWidget from "@/components/dashboard/TodayFocusWidget.vue";
import RemindersWidget from "@/components/dashboard/RemindersWidget.vue";
import FunnelWidget from "@/components/dashboard/FunnelWidget.vue";
import NewItemsWidget from "@/components/dashboard/NewItemsWidget.vue";
import { aiState, ensureAiStatus, requestDigest } from "@/composables/useAi";
import { useDashboardLayout } from "@/composables/useDashboardLayout";
import type { Counts, Health, Item, Opportunity } from "@/types";

const DIGEST_KEY = "panel2_ai_digest_v1";

const props = defineProps<{ counts: Counts; health: Health | null; dataVersion: number }>();
const emit = defineEmits<{ (e: "go", tab: string): void; (e: "profile"): void }>();

const layout = useDashboardLayout();
const manageOpen = ref(false);
const draggedId = ref("");

const stats = ref<StatRow[]>([]);
const runs = ref<RunRow[]>([]);
const loading = ref(false);
const oppHealth = ref<OpportunityHealth | null>(null);
const opportunities = ref<Opportunity[]>([]);
const sources = ref<SourceStat[]>([]);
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
const sparkValues = computed(() => byDate.value.slice(-7).map(([, n]) => n));
const sparkLabels = computed(() => byDate.value.slice(-7).map(([d]) => d));
const maxDay = computed(() => Math.max(1, ...byDate.value.map(([, n]) => n)));
const chartTotal = computed(() => byDate.value.reduce((sum, [, n]) => sum + n, 0));
const today = formatDateLong(new Date());

const upcomingDeadlines = computed(() =>
  opportunities.value
    .map((row) => ({ row, info: itemDeadlineInfo(row.deadline) }))
    .filter((entry) => entry.info.days !== null && entry.info.days >= 0 && entry.info.days <= 14)
    .sort((a, b) => (a.info.days ?? 0) - (b.info.days ?? 0))
    .slice(0, 5),
);

const healthSegments = computed(() => {
  const h = oppHealth.value;
  if (!h) return [];
  return [
    { label: "Aktiv", value: h.active, color: "#6ee7b7" },
    { label: "7 gündə bitir", value: h.expiring_soon, color: "#fcd34d" },
    { label: "Yenilənmə lazım", value: h.stale, color: "#c59bff" },
    { label: "Vaxtı keçmiş", value: h.expired, color: "#fb8b8b" },
    { label: "Arxiv", value: h.archived, color: "#6b7280" },
  ];
});

async function load() {
  loading.value = true;
  try {
    const [data, healthData, jobs, education, sourceData] = await Promise.all([
      getStats(),
      getOpportunityHealth(),
      getOpportunities("job").catch(() => [] as Opportunity[]),
      getOpportunities("education").catch(() => [] as Opportunity[]),
      getSources(6).catch(() => ({ ok: true, total: 0, items: [] })),
    ]);
    stats.value = data.stats;
    runs.value = data.runs;
    oppHealth.value = healthData;
    opportunities.value = [...jobs, ...education];
    sources.value = sourceData.items || [];
  } catch {
    stats.value = [];
    runs.value = [];
    oppHealth.value = null;
    opportunities.value = [];
    sources.value = [];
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

function onDragStart(id: string, event: DragEvent) {
  draggedId.value = id;
  event.dataTransfer?.setData("text/plain", id);
  if (event.dataTransfer) event.dataTransfer.effectAllowed = "move";
}

function onDrop(id: string) {
  if (draggedId.value) layout.reorder(draggedId.value, id);
  draggedId.value = "";
}

function spinSources() {
  void load();
}

onMounted(() => {
  loadSavedDigest();
  ensureAiStatus();
  void load();
  void loadRecommendations();
  void loadCompanies();
});
watch(
  () => props.dataVersion,
  () => {
    void load();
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

    <div class="widget-toolbar">
      <span class="note"
        >Vidjetləri sürükləyib sıralaya, ölçüsünü dəyişə və gizlədə bilərsiniz.</span
      >
      <div class="widget-toolbar-actions">
        <BaseButton size="sm" icon="settings" @click="manageOpen = !manageOpen">
          Vidjetləri idarə et
        </BaseButton>
        <BaseButton size="sm" variant="ghost" @click="layout.reset()">Sıfırla</BaseButton>
      </div>
    </div>

    <div v-if="manageOpen" class="panel widget-manager">
      <div class="panel-head">
        <h3>Vidjet idarəetməsi</h3>
        <span class="count-pill"
          >{{ layout.visibleWidgets.value.length }}/{{ layout.widgets.value.length }}</span
        >
      </div>
      <div class="widget-manager-list">
        <div v-for="widget in layout.widgets.value" :key="widget.id" class="widget-manager-row">
          <span>{{ layout.titleFor(widget.id) }}</span>
          <BaseButton
            size="sm"
            :variant="widget.visible ? 'primary' : 'secondary'"
            @click="layout.toggleVisible(widget.id)"
          >
            {{ widget.visible ? "Gizlət" : "Göstər" }}
          </BaseButton>
        </div>
      </div>
    </div>

    <div class="widget-grid">
      <article
        v-for="widget in layout.visibleWidgets.value"
        :key="widget.id"
        class="panel widget"
        :class="[`w-${widget.size}`, { dragging: draggedId === widget.id }]"
        draggable="true"
        @dragstart="onDragStart(widget.id, $event)"
        @dragover.prevent
        @drop="onDrop(widget.id)"
      >
        <div class="widget-head">
          <span class="widget-grip" aria-hidden="true">⋮⋮</span>
          <h3>{{ layout.titleFor(widget.id) }}</h3>
          <div class="widget-controls">
            <button
              type="button"
              class="widget-ctl"
              :title="'Yuxarı'"
              aria-label="Vidjeti yuxarı apar"
              @click="layout.move(widget.id, -1)"
            >
              ↑
            </button>
            <button
              type="button"
              class="widget-ctl"
              :title="'Aşağı'"
              aria-label="Vidjeti aşağı apar"
              @click="layout.move(widget.id, 1)"
            >
              ↓
            </button>
            <button
              type="button"
              class="widget-ctl"
              :title="'Ölçünü dəyiş'"
              aria-label="Vidjet ölçüsünü dəyiş"
              @click="layout.cycleSize(widget.id)"
            >
              ⤢
            </button>
            <button
              type="button"
              class="widget-ctl"
              title="Gizlət"
              aria-label="Vidjeti gizlət"
              @click="layout.toggleVisible(widget.id)"
            >
              ×
            </button>
          </div>
        </div>

        <div v-if="widget.id === 'focus'" class="widget-content">
          <TodayFocusWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'deadlines'" class="widget-content">
          <p v-if="loading" class="note">Yüklənir…</p>
          <p v-else-if="!upcomingDeadlines.length" class="note">Yaxın 14 gündə son tarix yoxdur.</p>
          <ul v-else class="deadline-list">
            <li v-for="entry in upcomingDeadlines" :key="entry.row.id">
              <span class="dl-chip" :class="`dl-${entry.info.tone}`">
                {{ entry.info.label }}
              </span>
              <a
                :href="safeUrl(entry.row.official_url || entry.row.source_url)"
                target="_blank"
                rel="noopener noreferrer"
              >
                <b>{{ entry.row.title }}</b>
                <small>{{ entry.row.organization }} · {{ entry.row.deadline }}</small>
              </a>
            </li>
          </ul>
        </div>

        <div v-else-if="widget.id === 'funnel'" class="widget-content">
          <FunnelWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'newItems'" class="widget-content">
          <NewItemsWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'reminders'" class="widget-content">
          <RemindersWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'sources'" class="widget-content">
          <template v-if="oppHealth">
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
            <div class="source-health-grid">
              <DonutChart
                :segments="healthSegments"
                :size="132"
                label="Mənbə sağlamlığı paylanması"
              />
              <ul v-if="sources.length" class="source-mini-list">
                <li v-for="source in sources.slice(0, 5)" :key="source.source + source.kind">
                  <span>{{ source.source }}</span>
                  <b>{{ source.total }}</b>
                </li>
              </ul>
            </div>
            <p class="note">Son yoxlama: {{ oppHealth.last_checked || "—" }}</p>
          </template>
          <p v-else class="note">Mənbə məlumatı yoxdur.</p>
          <div class="ai-actions">
            <BaseButton size="sm" variant="ghost" icon="refresh" @click="spinSources">
              Yenilə
            </BaseButton>
          </div>
        </div>

        <div v-else-if="widget.id === 'activity'" class="widget-content">
          <p v-if="loading" class="note">Yüklənir…</p>
          <template v-else>
            <div class="activity-head">
              <SparklineChart
                :values="sparkValues"
                :labels="sparkLabels"
                :height="54"
                label="Son 7 günün aktivliyi"
              />
              <span class="count-pill">Son 14 gün · {{ chartTotal }} qeyd</span>
            </div>
            <div class="chart">
              <div v-for="[d, n] in byDate" :key="d" class="bar-wrap">
                <div
                  class="bar"
                  :style="{ height: Math.max(4, Math.round((n / maxDay) * 120)) + 'px' }"
                ></div>
                <b>{{ n }}</b>
                <small>{{ d.slice(5) }}</small>
              </div>
            </div>
          </template>
        </div>

        <div v-else-if="widget.id === 'recommendations'" class="widget-content">
          <template v-if="recHasProfile">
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
          </template>
          <p v-else class="note">Uyğun vakansiyalar üçün profil yaradın.</p>
        </div>

        <div v-else-if="widget.id === 'companies'" class="widget-content">
          <div v-if="companies.length" class="company-grid">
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
          <p v-else class="note">Şirkət məlumatı yoxdur.</p>
        </div>

        <div v-else-if="widget.id === 'ai'" class="widget-content">
          <template v-if="aiState.available">
            <p v-if="digestLoading" class="state">AI düşünür… (lokal model, 5–15 san)</p>
            <p v-else-if="digestError" class="state error">{{ digestError }}</p>
            <p v-else-if="digestText" class="ai-digest">{{ digestText }}</p>
            <p v-else class="note">
              Son 24 saatın elanlarını qısa xülasə etmək üçün düyməni basın.
            </p>
            <div class="ai-actions">
              <button class="btn-secondary" :disabled="digestLoading" @click="loadDigest">
                {{ digestLoading ? "Hazırlanır…" : digestText ? "Yenidən yarat" : "Xülasə yarat" }}
              </button>
              <span v-if="digestTs" class="note">Son xülasə: {{ digestTs }}</span>
              <span class="count-pill ai-model-pill">{{ aiState.model }}</span>
            </div>
          </template>
          <p v-else class="note">AI köməkçi hazırda əlçatan deyil.</p>
        </div>

        <div v-else-if="widget.id === 'runs'" class="widget-content">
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
          <p v-if="!runs.length" class="note">Hələ yenilənmə qeydi yoxdur.</p>
        </div>

        <div v-else-if="widget.id === 'quick'" class="widget-content">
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
            Xaricdə iş və təhsil bölmələri rəsmi portal/proqram kataloqudur. Fərdi vakansiyalar
            yalnız hüquqi icazəli mənbələrdən əlavə olunur.
          </p>
        </div>
      </article>
    </div>
  </section>
</template>
