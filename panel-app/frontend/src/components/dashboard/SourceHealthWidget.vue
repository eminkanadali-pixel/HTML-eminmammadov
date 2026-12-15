<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { getSourceHealth, type SourceHealthResponse, type SourceHealthRow } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const data = ref<SourceHealthResponse | null>(null);
const loading = ref(true);
const error = ref("");

const vacancyRows = computed<SourceHealthRow[]>(() => {
  if (!data.value) return [];
  if (data.value.vacancy?.length) return data.value.vacancy;
  return (data.value.items || []).filter((row) => row.source_type === "vacancy");
});
const newsRows = computed<SourceHealthRow[]>(() => {
  if (!data.value) return [];
  if (data.value.news?.length) return data.value.news;
  return (data.value.items || []).filter((row) => row.source_type !== "vacancy");
});
const newsErrors = computed(() => newsRows.value.filter((row) => row.status === "error"));
const newsHealthy = computed(() => newsRows.value.filter((row) => row.status !== "error").length);

async function load() {
  loading.value = data.value === null;
  error.value = "";
  try {
    data.value = await getSourceHealth();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Mənbə sağlamlığı yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function label(status: string): string {
  if (status === "ok") return "İşlək";
  if (status === "stale") return "Köhnəlib";
  if (status === "error") return "Xəta";
  if (status === "pending") return "Gözlənir";
  return status;
}

onMounted(load);
</script>

<template>
  <div class="source-health">
    <div v-if="loading && !data" class="ws-skel" aria-busy="true">
      <span class="sr-only">Mənbələr yoxlanılır…</span>
      <div class="ws-skel-row">
        <div class="sk sk-line w20"></div>
        <div class="sk sk-line w20"></div>
        <div class="sk sk-line w20"></div>
      </div>
      <div v-for="n in 4" :key="n" class="ws-skel-row">
        <div class="sk sk-dot"></div>
        <div class="ws-skel-col">
          <div class="sk sk-line w60"></div>
          <div class="sk sk-line w40"></div>
        </div>
      </div>
    </div>
    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <div
      v-else-if="data && !data.total && !vacancyRows.length && !newsRows.length"
      class="widget-empty"
    >
      <AppIcon name="activity" :size="24" />
      <b>Mənbə məlumatı yoxdur</b>
      <p>Mənbələr yoxlanıldıqdan sonra sağlamlıq vəziyyəti burada görünəcək.</p>
    </div>
    <template v-else-if="data">
      <div class="health-summary">
        <span
          ><b>{{ data.total }}</b> aktiv mənbə</span
        >
        <span
          ><b>{{ data.healthy }}</b> işlək</span
        >
        <span
          ><b>{{ data.failing }}</b> xətalı</span
        >
        <span
          ><b>{{ vacancyRows.length }}</b> vakansiya</span
        >
        <span
          ><b>{{ newsRows.length }}</b> xəbər</span
        >
        <BaseButton size="sm" variant="ghost" icon="refresh" :loading="loading" @click="load">
          Yenilə
        </BaseButton>
      </div>

      <section class="health-group">
        <h4>VAKANSİYA mənbələri ({{ vacancyRows.length }})</h4>
        <ul v-if="vacancyRows.length" class="health-list vacancy-list">
          <li v-for="row in vacancyRows" :key="row.source">
            <span class="dot" :class="row.status"></span>
            <span class="name">
              <b>{{ row.source }}</b>
              <small>
                Son uğurlu: {{ row.last_success || "—" }} · Son elan: {{ row.items_found }}
              </small>
            </span>
            <span class="badge" :class="row.status">{{ label(row.status) }}</span>
          </li>
        </ul>
        <p v-else class="note">Vakansiya mənbəyi qeydiyyatda deyil.</p>
      </section>

      <section class="health-group">
        <h4>XƏBƏR mənbələri ({{ newsRows.length }})</h4>
        <p class="note news-compact">
          {{ newsHealthy }} işlək · {{ newsErrors.length }} xətalı
          <template v-if="!newsErrors.length">
            <AppIcon name="check" :size="12" /> xəta yoxdur
          </template>
        </p>
        <ul v-if="newsErrors.length" class="health-list error-compact">
          <li v-for="row in newsErrors.slice(0, 5)" :key="row.source">
            <span class="dot error"></span>
            <span class="name">{{ row.source }}</span>
            <small class="err">{{ row.last_error || "xəta" }}</small>
          </li>
          <li v-if="newsErrors.length > 5" class="note">+{{ newsErrors.length - 5 }} əlavə xəta</li>
        </ul>
      </section>
      <p class="note source-foot">Yenilənmə: {{ data.generated_at }}</p>
    </template>
  </div>
</template>

<style scoped>
.source-health {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.health-summary {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12px;
}
.health-group h4 {
  margin: 4px 0;
  font-size: 11px;
  letter-spacing: 0.06em;
  color: var(--tx3);
}
.health-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.health-list li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.vacancy-list {
  max-height: 260px;
  overflow: auto;
}
.name {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.name b {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.name small {
  color: var(--tx3);
  font-size: 10px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--tx3);
  flex: none;
}
.dot.ok {
  background: var(--ok);
}
.dot.stale {
  background: var(--warn);
}
.dot.error {
  background: var(--bad);
}
.badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 8px;
  background: color-mix(in srgb, var(--s3) 70%, transparent);
  color: var(--tx2);
}
.badge.ok {
  color: var(--ok);
}
.badge.stale {
  color: var(--warn);
}
.badge.error {
  color: var(--bad);
}
.news-compact {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 4px;
  font-size: 12px;
}
.error-compact li {
  font-size: 11px;
}
.error-compact .err {
  flex: 1;
  color: var(--bad);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.source-foot {
  font-size: 11px;
}
</style>
