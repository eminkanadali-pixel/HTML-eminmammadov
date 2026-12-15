<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { getApplicationsSummary, type ApplicationsSummary } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseProgress from "@/components/ui/BaseProgress.vue";

const props = defineProps<{ dataVersion?: number }>();

const loading = ref(true);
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
  loading.value = summary.value === null;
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

const totalStages = () => STAGES.reduce((sum, stage) => sum + stageCount(stage.key), 0);

onMounted(load);
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="widget-body">
    <div v-if="loading" class="ws-skel" aria-busy="true">
      <span class="sr-only">Müraciət hunisi yüklənir…</span>
      <div class="ws-skel-row">
        <div class="sk sk-line w20"></div>
        <div class="sk sk-line w20"></div>
        <div class="sk sk-line w20"></div>
      </div>
      <div v-for="n in 3" :key="n" class="ws-skel-row">
        <div class="sk sk-line w20"></div>
        <div class="sk sk-line w70"></div>
      </div>
    </div>
    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <div v-else-if="!summary || totalStages() === 0" class="widget-empty">
      <AppIcon name="clipboard" :size="24" />
      <b>Hələ müraciət statusu yoxdur</b>
      <p>Elanlarda status seçəndə huni burada dolacaq.</p>
    </div>
    <template v-else>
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
      <div class="funnel-bars">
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
