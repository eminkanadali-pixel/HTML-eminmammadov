<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { getApplicationsSummary, type ApplicationsSummary } from "@/api/client";
import BaseProgress from "@/components/ui/BaseProgress.vue";

const props = defineProps<{ dataVersion?: number }>();

const loading = ref(false);
const error = ref("");
const summary = ref<ApplicationsSummary | null>(null);

const STAGES = [
  { key: "cv", label: "Göndərilib" },
  { key: "preparing", label: "Hazırlanır" },
  { key: "interview", label: "Müsahibə" },
  { key: "offer", label: "Təklif" },
  { key: "no", label: "Rədd" },
];

async function load() {
  loading.value = true;
  error.value = "";
  try {
    summary.value = await getApplicationsSummary();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "CRM xülasəsi yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function stageCount(key: string): number {
  const counts = summary.value?.by_status || {};
  if (key === "interview") return (counts.interview || 0) + (counts.reply || 0);
  return counts[key] || 0;
}

onMounted(load);
watch(() => props.dataVersion, load);
</script>

<template>
  <div class="widget-body">
    <p v-if="loading" class="note">Yüklənir…</p>
    <p v-else-if="error" class="state error">{{ error }}</p>
    <template v-else-if="summary">
      <div class="funnel-summary">
        <span
          ><b>{{ summary.applied }}</b> müraciət</span
        >
        <span
          ><b>{{ summary.response_rate }}%</b> cavab faizi</span
        >
        <span
          ><b>{{ summary.notes.total }}</b> qeyd</span
        >
        <span
          ><b>{{ summary.reminders.open }}</b> aktiv xatırlatma</span
        >
      </div>
      <p v-if="!summary.applied" class="note">Hələ heç bir elana müraciət statusu verilməyib.</p>
      <div v-else class="funnel-bars">
        <div v-for="stage in STAGES" :key="stage.key" class="funnel-row">
          <span>{{ stage.label }}</span>
          <BaseProgress
            :value="stageCount(stage.key)"
            :max="Math.max(1, summary.applied)"
            :label="stage.label + ' sayı'"
            :tone="stage.key === 'offer' ? 'success' : stage.key === 'no' ? 'danger' : 'accent'"
          />
          <b>{{ stageCount(stage.key) }}</b>
        </div>
      </div>
    </template>
  </div>
</template>
