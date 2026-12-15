<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  getCompanies,
  getOpportunityHealth,
  getOpportunities,
  getRuleRecommendations,
  getSources,
  getStats,
  type Company,
  type OpportunityHealth,
  type RunRow,
  type SourceStat,
  type StatRow,
} from "@/api/client";
import { formatDateFull, itemDeadlineInfo } from "@/lib/dates";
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
import RatesWidget from "@/components/dashboard/RatesWidget.vue";
import SourceHealthWidget from "@/components/dashboard/SourceHealthWidget.vue";
import DailySummaryWidget from "@/components/dashboard/DailySummaryWidget.vue";
import DeadlineRadarWidget from "@/components/dashboard/DeadlineRadarWidget.vue";
import LiveFeedWidget from "@/components/dashboard/LiveFeedWidget.vue";
import PipelineWidget from "@/components/dashboard/PipelineWidget.vue";
import TodayWidget from "@/components/dashboard/TodayWidget.vue";
import CalendarMiniWidget from "@/components/dashboard/CalendarMiniWidget.vue";
import { useDashboardLayout } from "@/composables/useDashboardLayout";
import { DEADLINE_CATEGORIES, useDeadlineBoard } from "@/composables/useDeadlineBoard";
import type { Counts, Health, Item, Opportunity } from "@/types";

const props = defineProps<{ counts: Counts; health: Health | null; dataVersion: number }>();
const emit = defineEmits<{ (e: "go", tab: string): void; (e: "profile"): void }>();

const layout = useDashboardLayout();
const board = useDeadlineBoard();
const manageOpen = ref(false);
const draggedId = ref("");
const liveWidgets = ["radar", "liveFeed", "pipeline"];

const stats = ref<StatRow[]>([]);
const runs = ref<RunRow[]>([]);
const loading = ref(true);
const loadError = ref("");
const oppHealth = ref<OpportunityHealth | null>(null);
const opportunities = ref<Opportunity[]>([]);
const sources = ref<SourceStat[]>([]);
const recItems = ref<Item[]>([]);
const recNeedsSettings = ref(false);
const recHasRules = ref(false);
const recLoading = ref(true);
const recError = ref("");
const companies = ref<Company[]>([]);
const companiesLoading = ref(true);
const companiesError = ref("");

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

const now = new Date();
const greeting = computed(() => {
  const hour = now.getHours();
  if (hour < 5) return "Gecəniz xeyir";
  if (hour < 12) return "Sabahınız xeyir";
  if (hour < 18) return "Günortanız xeyir";
  return "Axşamınız xeyir";
});
const greetingChars = computed(() => greeting.value.split(""));
const nearestDeadline = computed(() => {
  const list = board.events.value
    .filter(
      (event) => DEADLINE_CATEGORIES[event.category].radar && event.days >= 0 && event.days <= 90,
    )
    .sort((a, b) => a.days - b.days || a.date.localeCompare(b.date));
  return list[0] || null;
});
const dateLine = computed(() => {
  const base = formatDateFull(now);
  if (board.loading.value && !board.events.value.length) return base;
  if (board.error.value && !board.events.value.length) return base;
  const nearest = nearestDeadline.value;
  if (!nearest) return `${base} · Yaxın 90 gündə son tarix yoxdur.`;
  if (nearest.days === 0) return `${base} · Ən yaxın son tarix bu gündür: ${nearest.title}.`;
  return `${base} · Ən yaxın son tarix ${nearest.days} gün sonradır: ${nearest.title}.`;
});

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
    { label: "Aktiv", value: h.active, color: "var(--ok)" },
    { label: "7 gündə bitir", value: h.expiring_soon, color: "var(--warn)" },
    { label: "Yenilənmə lazım", value: h.stale, color: "var(--ac)" },
    { label: "Vaxtı keçmiş", value: h.expired, color: "var(--bad)" },
    { label: "Arxiv", value: h.archived, color: "var(--tx3)" },
  ];
});

async function load() {
  loading.value = stats.value.length === 0;
  loadError.value = "";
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
  } catch (cause) {
    loadError.value = cause instanceof Error ? cause.message : "Məlumat yüklənmədi";
    stats.value = [];
    runs.value = [];
    oppHealth.value = null;
    opportunities.value = [];
    sources.value = [];
  } finally {
    loading.value = false;
  }
}

async function loadRecommendations() {
  recLoading.value = recItems.value.length === 0;
  recError.value = "";
  try {
    const data = await getRuleRecommendations(8);
    recNeedsSettings.value = Boolean(data.needs_settings);
    recHasRules.value = Boolean(data.has_rules);
    recItems.value = data.items || [];
  } catch (cause) {
    recError.value = cause instanceof Error ? cause.message : "Tövsiyələr yüklənmədi";
    recNeedsSettings.value = false;
    recHasRules.value = false;
    recItems.value = [];
  } finally {
    recLoading.value = false;
  }
}

async function loadCompanies() {
  companiesLoading.value = companies.value.length === 0;
  companiesError.value = "";
  try {
    const data = await getCompanies();
    companies.value = data.items || [];
  } catch (cause) {
    companiesError.value = cause instanceof Error ? cause.message : "Şirkətlər yüklənmədi";
    companies.value = [];
  } finally {
    companiesLoading.value = false;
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
  void load();
  void loadRecommendations();
  void loadCompanies();
  void board.ensureLoaded(props.dataVersion);
});
watch(
  () => props.dataVersion,
  () => {
    void load();
    void loadRecommendations();
    void loadCompanies();
    void board.ensureLoaded(props.dataVersion);
  },
);
</script>

<template>
  <section class="dashboard">
    <section class="hello" aria-label="Salamlama">
      <div class="hello-main">
        <h2 :aria-label="greeting">
          <span
            v-for="(char, index) in greetingChars"
            :key="`${index}-${char}`"
            class="hello-letter"
            :style="{ '--k': index }"
            aria-hidden="true"
            >{{ char === " " ? "\u00a0" : char }}</span
          >
        </h2>
        <p>{{ dateLine }}</p>
      </div>
      <div class="hello-actions">
        <button class="hello-btn pri" type="button" @click="emit('go', 'all')">
          <AppIcon name="layers" :size="17" />
          Bütün elanlar
        </button>
        <button class="hello-btn" type="button" @click="emit('go', 'abroad_education')">
          <AppIcon name="school" :size="17" />
          Xaricdə təhsil
        </button>
        <button class="hello-btn" type="button" @click="emit('go', 'starred')">
          <AppIcon name="star" :size="17" />
          Ulduzlar
        </button>
      </div>
    </section>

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
        :class="[
          `w-${widget.size}`,
          { dragging: draggedId === widget.id, 'widget-live': liveWidgets.includes(widget.id) },
        ]"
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

        <div v-if="widget.id === 'radar'" class="widget-content">
          <DeadlineRadarWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'liveFeed'" class="widget-content">
          <LiveFeedWidget
            :data-version="dataVersion"
            :stats="stats"
            :total-count="counts.all?.total ?? 0"
          />
        </div>

        <div v-else-if="widget.id === 'pipeline'" class="widget-content">
          <PipelineWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'today'" class="widget-content">
          <TodayWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'calendar'" class="widget-content">
          <CalendarMiniWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'focus'" class="widget-content">
          <TodayFocusWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'deadlines'" class="widget-content">
          <div v-if="loading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Son tarixlər yüklənir…</span>
            <div v-for="n in 3" :key="n" class="ws-skel-row">
              <div class="sk sk-line w20"></div>
              <div class="ws-skel-col">
                <div class="sk sk-line w80"></div>
                <div class="sk sk-line w50"></div>
              </div>
            </div>
          </div>
          <div v-else-if="loadError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ loadError }}</p>
            <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
          </div>
          <div v-else-if="!upcomingDeadlines.length" class="widget-empty">
            <AppIcon name="calendar" :size="24" />
            <b>Yaxın 14 gündə son tarix yoxdur</b>
            <p>Aktiv fürsətlərdə son tarix yaxınlaşdıqda burada göstəriləcək.</p>
          </div>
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

        <div v-else-if="widget.id === 'rates'" class="widget-content">
          <RatesWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'sourceHealth'" class="widget-content">
          <SourceHealthWidget />
        </div>

        <div v-else-if="widget.id === 'sources'" class="widget-content">
          <div v-if="loading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Mənbə statistikası yüklənir…</span>
            <div class="ws-skel-row">
              <div class="sk sk-line w20"></div>
              <div class="sk sk-line w20"></div>
              <div class="sk sk-line w20"></div>
            </div>
            <div class="sk sk-big"></div>
          </div>
          <div v-else-if="loadError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ loadError }}</p>
            <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
          </div>
          <div v-else-if="!oppHealth" class="widget-empty">
            <AppIcon name="layers" :size="24" />
            <b>Mənbə məlumatı yoxdur</b>
            <p>Mövcud fürsətlərin vəziyyəti yüklənəndə burada görünəcək.</p>
          </div>
          <template v-else>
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
          <div class="ai-actions">
            <BaseButton size="sm" variant="ghost" icon="refresh" @click="spinSources">
              Yenilə
            </BaseButton>
          </div>
        </div>

        <div v-else-if="widget.id === 'activity'" class="widget-content">
          <div v-if="loading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Aktivlik yüklənir…</span>
            <div class="sk sk-line w40"></div>
            <div class="ws-skel-row">
              <div v-for="n in 6" :key="n" class="sk sk-bar"></div>
            </div>
          </div>
          <div v-else-if="loadError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ loadError }}</p>
            <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
          </div>
          <div v-else-if="!byDate.length" class="widget-empty">
            <AppIcon name="activity" :size="24" />
            <b>Aktivlik qeydi yoxdur</b>
            <p>Yeniləmələrdən sonra günlük aktivlik burada görünəcək.</p>
          </div>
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
          <div v-if="recLoading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Tövsiyələr yüklənir…</span>
            <div v-for="n in 3" :key="n" class="ws-skel-row">
              <div class="ws-skel-col">
                <div class="sk sk-line w80"></div>
                <div class="sk sk-line w50"></div>
              </div>
            </div>
          </div>
          <div v-else-if="recError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ recError }}</p>
            <BaseButton size="sm" icon="refresh" @click="loadRecommendations">
              Yenidən cəhd et
            </BaseButton>
          </div>
          <div v-else-if="recNeedsSettings" class="widget-empty">
            <AppIcon name="star" :size="24" />
            <b>Qaydalar təyin olunmayıb</b>
            <p>
              Uyğun vakansiyalar üçün Ayarlarda maraq sahələri açar sözlərini, şəhəri və ya mənbə
              növünü qeyd edin.
            </p>
          </div>
          <div v-else-if="!recHasRules" class="widget-empty">
            <AppIcon name="star" :size="24" />
            <b>Qaydalar yüklənmədi</b>
            <p>Ayarlardakı tövsiyə qaydalarını yoxlayın.</p>
          </div>
          <div v-else-if="!recItems.length" class="widget-empty">
            <AppIcon name="star" :size="24" />
            <b>Uyğun vakansiya tapılmadı</b>
            <p>Ayarlardakı qaydalara uyğun aktiv vakansiya yoxdur.</p>
          </div>
          <div v-else class="rec-list">
            <a
              v-for="item in recItems"
              :key="item.uid"
              :href="safeUrl(item.url)"
              target="_blank"
              rel="noopener noreferrer"
              class="rec-item"
            >
              <span class="rec-main">
                <b>{{ item.title }}</b>
                <small>{{ item.company || item.source }} · {{ item.location || "—" }}</small>
                <small class="rec-reasons">{{ (item.rule_reasons || []).join(" · ") }}</small>
              </span>
              <AppIcon name="arrowUpRight" :size="15" />
            </a>
          </div>
          <div class="ai-actions">
            <button class="btn-secondary" @click="emit('go', 'settings')">
              <AppIcon name="settings" :size="14" /> Ayarları aç
            </button>
          </div>
        </div>

        <div v-else-if="widget.id === 'companies'" class="widget-content">
          <div v-if="companiesLoading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Şirkətlər yüklənir…</span>
            <div class="ws-skel-grid">
              <div v-for="n in 4" :key="n" class="ws-skel-row">
                <div class="sk sk-circle-sm"></div>
                <div class="ws-skel-col">
                  <div class="sk sk-line w70"></div>
                  <div class="sk sk-line w50"></div>
                </div>
              </div>
            </div>
          </div>
          <div v-else-if="companiesError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ companiesError }}</p>
            <BaseButton size="sm" icon="refresh" @click="loadCompanies">
              Yenidən cəhd et
            </BaseButton>
          </div>
          <div v-else-if="companies.length" class="company-grid">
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
          <div v-else class="widget-empty">
            <AppIcon name="briefcase" :size="24" />
            <b>Şirkət məlumatı yoxdur</b>
            <p>Şirkət kataloqu doldurulanda burada görünəcək.</p>
          </div>
        </div>

        <div v-else-if="widget.id === 'dailySummary'" class="widget-content">
          <DailySummaryWidget :data-version="dataVersion" />
        </div>

        <div v-else-if="widget.id === 'runs'" class="widget-content">
          <div v-if="loading" class="ws-skel" aria-busy="true">
            <span class="sr-only">Yenilənmələr yüklənir…</span>
            <div v-for="n in 3" :key="n" class="ws-skel-row">
              <div class="sk sk-line w40"></div>
              <div class="sk sk-line w20"></div>
              <div class="sk sk-line w20"></div>
            </div>
          </div>
          <div v-else-if="loadError" class="widget-error" role="alert">
            <AppIcon name="cloud" :size="22" />
            <p>{{ loadError }}</p>
            <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
          </div>
          <div v-else-if="!runs.length" class="widget-empty">
            <AppIcon name="clock" :size="24" />
            <b>Hələ yenilənmə qeydi yoxdur</b>
            <p>İlk yeniləmədən sonra tarixçə burada göstəriləcək.</p>
          </div>
          <table v-else class="runs">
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
<style scoped>
.rec-reasons {
  color: var(--ok);
  opacity: 0.9;
  font-size: 10px;
}
</style>
