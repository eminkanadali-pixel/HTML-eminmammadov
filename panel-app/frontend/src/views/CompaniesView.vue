<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  getCompanyStats,
  getManualWatch,
  type CompanyStat,
  type CompanyStatsResponse,
  type ManualWatchItem,
} from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();
const data = ref<CompanyStatsResponse | null>(null);
const loading = ref(false);
const error = ref("");
const days = ref(90);
const manualWatch = ref<ManualWatchItem[]>([]);
const query = ref("");
const selected = ref("");

const filtered = computed(() => {
  const rows = data.value?.companies || [];
  const needle = query.value.trim().toLowerCase();
  if (!needle) return rows;
  return rows.filter(
    (row) =>
      row.name.toLowerCase().includes(needle) ||
      row.sector.toLowerCase().includes(needle) ||
      row.city.toLowerCase().includes(needle),
  );
});

const selectedCompany = computed(
  () => (data.value?.companies || []).find((row) => row.name === selected.value) || null,
);

const recentJobs = computed(() => {
  const rows = data.value?.recent_jobs || [];
  if (!selected.value) return rows.slice(0, 30);
  return rows.filter((row) => row.company === selected.value).slice(0, 50);
});

const timeline = computed(() => {
  const rows = data.value?.history || [];
  if (!selected.value) return rows.slice(0, 40);
  return rows.filter((row) => row.company === selected.value).slice(0, 60);
});

const maxDaily = computed(() => {
  const daily = selectedCompany.value?.daily || [];
  return Math.max(1, ...daily.map((row) => row.count));
});

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const [statsData, watchData] = await Promise.all([
      getCompanyStats(days.value),
      getManualWatch().catch(() => ({ ok: true, total: 0, items: [] as ManualWatchItem[] })),
    ]);
    manualWatch.value = watchData.items || [];
    data.value = statsData;
    if (selected.value && !data.value.companies.some((row) => row.name === selected.value)) {
      selected.value = "";
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Şirkət statistikası yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function select(company: CompanyStat) {
  selected.value = selected.value === company.name ? "" : company.name;
}

onMounted(load);
watch(days, load);
watch(() => props.dataVersion, load);
</script>

<template>
  <section class="companies-page">
    <div class="section-head">
      <div>
        <span class="eyebrow">KARYERA ANALİTİKASI</span>
        <h2>Şirkətlər və vakansiya tarixçəsi</h2>
      </div>
      <div class="section-head-right">
        <select v-model.number="days" aria-label="Dövr">
          <option :value="30">Son 30 gün</option>
          <option :value="90">Son 90 gün</option>
          <option :value="365">Son 1 il</option>
        </select>
        <BaseButton size="sm" icon="refresh" :loading="loading" @click="load">Yenilə</BaseButton>
      </div>
    </div>

    <p v-if="error" class="state error">{{ error }}</p>
    <template v-else-if="data">
      <div class="stat-grid company-summary">
        <div class="panel stat">
          <span class="stat-info">
            <b>{{ data.total_companies }}</b>
            <small>Şirkət</small>
          </span>
        </div>
        <div class="panel stat">
          <span class="stat-info">
            <b>{{ data.total_jobs }}</b>
            <small>Ümumi vakansiya</small>
          </span>
        </div>
        <div class="panel stat">
          <span class="stat-info">
            <b>{{ data.recent_total }}</b>
            <small>Son {{ data.days }} gündə</small>
          </span>
        </div>
        <div class="panel stat">
          <span class="stat-info">
            <b>{{ data.generated_at }}</b>
            <small>Yenilənmə</small>
          </span>
        </div>
      </div>

      <div class="filters">
        <input
          v-model="query"
          class="preset-input"
          placeholder="Şirkət, sahə və ya şəhər axtar…"
          aria-label="Şirkət axtarışı"
        />
        <button v-if="selected" type="button" class="secondary" @click="selected = ''">
          Seçimi təmizlə: {{ selected }}
        </button>
      </div>

      <div class="companies-grid">
        <div class="panel companies-table-wrap">
          <table class="companies-table">
            <thead>
              <tr>
                <th>Şirkət</th>
                <th>Sahə</th>
                <th>Ümumi</th>
                <th>Son {{ data.days }} gün</th>
                <th>İlk elan</th>
                <th>Son elan</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="company in filtered"
                :key="company.name"
                :class="{ selected: selected === company.name }"
                @click="select(company)"
              >
                <td>
                  <b>{{ company.name }}</b>
                  <small v-if="company.city"> · {{ company.city }}</small>
                </td>
                <td>{{ company.sector || "—" }}</td>
                <td>{{ company.total_jobs }}</td>
                <td>{{ company.recent_jobs }}</td>
                <td>{{ company.first_at || "—" }}</td>
                <td>{{ company.last_at || "—" }}</td>
              </tr>
              <tr v-if="!filtered.length">
                <td colspan="6" class="note">Uyğun şirkət tapılmadı.</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="panel company-detail">
          <h3>{{ selected ? selected : "Şirkət seçin" }}</h3>
          <template v-if="selectedCompany">
            <p class="note">
              {{ selectedCompany.sector || "Sahə göstərilməyib" }}
              <template v-if="selectedCompany.active_days">
                · {{ selectedCompany.active_days }} aktiv gün
              </template>
            </p>
            <div v-if="selectedCompany.daily.length" class="daily-bars">
              <div
                v-for="day in [...selectedCompany.daily].reverse()"
                :key="day.date"
                class="daily-bar"
                :title="`${day.date}: ${day.count} elan`"
              >
                <span :style="{ height: `${Math.max(8, (day.count / maxDaily) * 100)}%` }"></span>
                <small>{{ day.date.slice(5) }}</small>
              </div>
            </div>
            <p v-if="selectedCompany.careers_url" class="note">
              <a :href="selectedCompany.careers_url" target="_blank" rel="noopener noreferrer">
                Rəsmi karyera səhifəsi <AppIcon name="external" :size="12" />
              </a>
            </p>
          </template>
          <p v-else class="note">
            Cədvəldən şirkət seçin — günlük elan sayı və tarixçə göstəriləcək.
          </p>
        </div>
      </div>

      <div v-if="manualWatch.length" class="panel manual-watch">
        <h3>Manual izləmə ({{ manualWatch.length }})</h3>
        <p class="note">
          Avtomatik çəkilməyən qurumlar üçün rəsmi karyera səhifələrinə birbaşa keçidlər.
        </p>
        <div class="manual-grid">
          <a
            v-for="item in manualWatch"
            :key="item.name"
            class="manual-link"
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            :title="item.reason"
          >
            <span>{{ item.name }}</span>
            <AppIcon name="external" :size="12" />
          </a>
        </div>
      </div>

      <div class="history-grid">
        <div class="panel">
          <h3>Elan tarixçəsi {{ selected ? `· ${selected}` : "" }}</h3>
          <ul class="history-timeline">
            <li v-for="(row, index) in timeline" :key="row.date + row.company + index">
              <span class="chip">{{ row.date }}</span>
              <b>{{ row.company }}</b>
              <span>{{ row.count }} elan</span>
            </li>
            <li v-if="!timeline.length" class="note">Bu dövrdə tarixçə yoxdur.</li>
          </ul>
        </div>
        <div class="panel">
          <h3>Son vakansiyalar {{ selected ? `· ${selected}` : "" }}</h3>
          <ul class="recent-job-list">
            <li v-for="job in recentJobs" :key="job.uid">
              <a :href="job.url" target="_blank" rel="noopener noreferrer">{{ job.title }}</a>
              <small>{{ job.company }} · {{ job.published || "—" }}</small>
            </li>
            <li v-if="!recentJobs.length" class="note">Bu dövrdə vakansiya yoxdur.</li>
          </ul>
        </div>
      </div>
    </template>
    <p v-else-if="loading" class="note">Yüklənir…</p>
  </section>
</template>

<style scoped>
.companies-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.company-summary .stat {
  cursor: default;
}
.companies-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(260px, 1fr);
  gap: 14px;
}
.companies-table-wrap {
  overflow: auto;
  max-height: 460px;
}
.companies-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.companies-table th,
.companies-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--line);
}
.companies-table tbody tr {
  cursor: pointer;
}
.companies-table tbody tr:hover,
.companies-table tbody tr.selected {
  background: color-mix(in srgb, var(--s3) 60%, transparent);
}
.companies-table small {
  opacity: 0.65;
}
.company-detail h3 {
  margin: 0 0 6px;
}
.daily-bars {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  height: 110px;
  margin: 12px 0;
}
.daily-bar {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  gap: 3px;
  height: 100%;
  min-width: 0;
}
.daily-bar span {
  width: 100%;
  max-width: 14px;
  background: var(--info);
  border-radius: 3px 3px 0 0;
}
.daily-bar small {
  font-size: 9px;
  opacity: 0.65;
  transform: rotate(-45deg);
  white-space: nowrap;
}
.history-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.history-timeline,
.recent-job-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 360px;
  overflow: auto;
  font-size: 13px;
}
.history-timeline li {
  display: flex;
  align-items: center;
  gap: 8px;
}
.recent-job-list li {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.recent-job-list small {
  opacity: 0.65;
  font-size: 11px;
}
.manual-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 7px;
  margin-top: 8px;
  max-height: 250px;
  overflow: auto;
}
.manual-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 7px 9px;
  border-radius: 8px;
  border: 1px solid var(--line);
  font-size: 12px;
  text-decoration: none;
  color: inherit;
}
.manual-link:hover {
  background: var(--s3);
}
@media (max-width: 900px) {
  .companies-grid,
  .history-grid {
    grid-template-columns: 1fr;
  }
}
</style>
