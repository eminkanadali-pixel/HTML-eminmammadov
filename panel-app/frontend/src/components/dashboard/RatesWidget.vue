<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { getRates, type RatesResponse } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();
const data = ref<RatesResponse | null>(null);
const loading = ref(true);
const error = ref("");
const WANTED = ["USD", "EUR", "TRY", "RUB", "GBP", "AED", "GEL"];

const shown = computed(() => {
  const items = data.value?.items || [];
  const top = items.filter((r) => WANTED.includes(r.code));
  return (top.length ? top : items).slice(0, 7);
});

async function load() {
  loading.value = data.value === null;
  error.value = "";
  try {
    data.value = await getRates();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Məzənnə yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function money(value: number): string {
  return Number(value).toFixed(4);
}

onMounted(load);
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="rates-widget">
    <div v-if="loading" class="ws-skel" aria-busy="true">
      <span class="sr-only">CBAR məzənnələri yüklənir…</span>
      <div class="rates-grid">
        <div v-for="n in 6" :key="n" class="rate-skel">
          <div class="sk sk-line w40"></div>
          <div class="sk sk-line w70"></div>
          <div class="sk sk-line w55"></div>
        </div>
      </div>
    </div>
    <div v-else-if="error && !data?.items?.length" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <template v-else>
      <div v-if="shown.length" class="rates-grid">
        <div v-for="rate in shown" :key="rate.code" class="rate-card">
          <span class="rate-code">{{ rate.code }}</span>
          <b>{{ money(rate.value / (rate.nominal || 1)) }}</b>
          <small>1 {{ rate.code }} = ₼</small>
        </div>
      </div>
      <div v-else class="widget-empty">
        <AppIcon name="activity" :size="24" />
        <b>Məzənnə məlumatı yoxdur</b>
        <p>CBAR məzənnələri əlçatan olduqda burada göstəriləcək.</p>
      </div>
      <div class="rates-foot">
        <small v-if="data?.date">CBAR: {{ data.date }}</small>
        <small v-if="data?.stale" class="warn">Köhnə keş</small>
        <small v-if="data?.error" class="warn">{{ data.error }}</small>
        <BaseButton size="sm" variant="ghost" icon="refresh" :loading="loading" @click="load">
          Yenilə
        </BaseButton>
      </div>
    </template>
  </div>
</template>

<style scoped>
.rates-widget {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rates-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(92px, 1fr));
  gap: 8px;
}
.rate-card,
.rate-skel {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 10px;
  border-radius: var(--r-xs);
  background: color-mix(in srgb, var(--s3) 65%, transparent);
  border: 1px solid var(--line);
}
.rate-skel .sk-line {
  height: 8px;
}
.rate-code {
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--tx3);
}
.rate-card b {
  font-size: 16px;
  font-variant-numeric: tabular-nums;
}
.rate-card small {
  font-size: 10px;
  color: var(--tx3);
}
.rates-foot {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--tx2);
}
.warn {
  color: var(--warn);
}
</style>
