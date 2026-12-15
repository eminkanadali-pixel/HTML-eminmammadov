<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { getDailySummary, type DailySummary } from "@/api/client";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();
const data = ref<DailySummary | null>(null);
const loading = ref(true);
const error = ref("");

async function load() {
  loading.value = data.value === null;
  error.value = "";
  try {
    data.value = await getDailySummary();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Xülasə yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function dueLabel(days: number): string {
  if (days <= 0) return "bu gün";
  return `${days} gün qalıb`;
}

onMounted(load);
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="daily-summary">
    <div v-if="loading && !data" class="ws-skel" aria-busy="true">
      <span class="sr-only">Xülasə hesablanır…</span>
      <div class="ws-skel-row">
        <div class="sk sk-big"></div>
        <div class="sk sk-big"></div>
        <div class="sk sk-big"></div>
      </div>
      <div class="ws-skel-grid">
        <div v-for="n in 4" :key="n" class="ws-skel-col">
          <div class="sk sk-line w40"></div>
          <div class="sk sk-line w80"></div>
          <div class="sk sk-line w65"></div>
        </div>
      </div>
    </div>
    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <template v-else-if="data">
      <div class="summary-top">
        <div class="summary-kpi">
          <b>{{ data.new_today }}</b>
          <small>bu gün yeni elan</small>
        </div>
        <div class="summary-kpi">
          <b>{{ data.upcoming_deadlines.length }}</b>
          <small>7 gündə son tarix</small>
        </div>
        <div class="summary-kpi">
          <b>{{ data.source_error_count }}</b>
          <small>mənbə xətası</small>
        </div>
        <BaseButton size="sm" variant="ghost" icon="refresh" :loading="loading" @click="load">
          Yenilə
        </BaseButton>
      </div>

      <div class="summary-grid">
        <div class="summary-block">
          <h4>Ən çox yeni elan verən şirkətlər</h4>
          <ul v-if="data.top_companies.length" class="summary-list">
            <li v-for="row in data.top_companies" :key="row.company">
              <span>{{ row.company }}</span>
              <b>{{ row.count }}</b>
            </li>
          </ul>
          <p v-else class="note">Bu gün yeni şirkət elanı yoxdur.</p>
        </div>

        <div class="summary-block">
          <h4>Yaxın 7 gündə son tarixlər</h4>
          <ul v-if="data.upcoming_deadlines.length" class="summary-list">
            <li v-for="row in data.upcoming_deadlines" :key="row.kind + row.title">
              <a :href="safeUrl(row.url)" target="_blank" rel="noopener noreferrer">
                <span>{{ row.title }}</span>
              </a>
              <b class="due-chip">{{ dueLabel(row.days_left) }}</b>
            </li>
          </ul>
          <p v-else class="note">Yaxın 7 gündə son tarix yoxdur.</p>
        </div>

        <div class="summary-block">
          <h4>Üstünlük sözlərinə uyğun ən yaxşı 5 elan</h4>
          <ul v-if="data.top_boosted.length" class="summary-list">
            <li v-for="item in data.top_boosted" :key="item.uid">
              <a :href="safeUrl(item.url)" target="_blank" rel="noopener noreferrer">
                <span>{{ item.title }}</span>
                <small>{{
                  (item.rule_reasons || []).join(" · ") || item.company || item.source
                }}</small>
              </a>
            </li>
          </ul>
          <p v-else-if="!data.boost_keywords.length" class="note">
            Ayarlarda “Üstünlük sözləri” əlavə edin.
          </p>
          <p v-else class="note">Üstünlük sözlərinə uyğun elan tapılmadı.</p>
        </div>

        <div class="summary-block">
          <h4>Mənbə xətaları</h4>
          <ul v-if="data.source_errors.length" class="summary-list error-list">
            <li v-for="row in data.source_errors" :key="row.source + row.error">
              <span>
                <b>{{ row.source }}</b>
                <small>{{ row.error || "xəta" }}</small>
              </span>
            </li>
          </ul>
          <p v-else class="note">
            <AppIcon name="check" :size="13" /> Aktiv mənbələrdə xəta yoxdur.
          </p>
        </div>
      </div>
      <p class="note summary-foot">Real baza əsasında hesablandı · {{ data.generated_at }}</p>
    </template>
  </div>
</template>

<style scoped>
.daily-summary {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.summary-top {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.summary-kpi {
  display: flex;
  flex-direction: column;
  min-width: 92px;
}
.summary-kpi b {
  font-size: 20px;
  font-variant-numeric: tabular-nums;
}
.summary-kpi small {
  color: var(--tx2);
  font-size: 11px;
}
.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.summary-block h4 {
  margin: 0 0 6px;
  font-size: 12px;
  color: var(--tx2);
}
.summary-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 12px;
  max-height: 150px;
  overflow: auto;
}
.summary-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.summary-list a {
  display: flex;
  flex-direction: column;
  gap: 1px;
  color: inherit;
  text-decoration: none;
  min-width: 0;
}
.summary-list a span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.summary-list small {
  color: var(--tx3);
  font-size: 10px;
}
.due-chip {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 8px;
  background: color-mix(in srgb, var(--warn) 16%, transparent);
  color: var(--warn);
  white-space: nowrap;
}
.error-list li {
  align-items: flex-start;
}
.error-list span {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}
.error-list small {
  color: var(--bad);
  word-break: break-word;
}
.summary-foot {
  font-size: 11px;
}
@media (max-width: 700px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
