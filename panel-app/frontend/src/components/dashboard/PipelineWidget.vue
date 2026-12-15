<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { getApplicationsSummary, type ApplicationsSummary } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();

type StageKey = "starred" | "preparing" | "cv" | "interview" | "offer";

const STAGES: { key: StageKey; label: string; color: string }[] = [
  { key: "starred", label: "Maraqlı", color: "var(--ac)" },
  { key: "preparing", label: "Hazırlanır", color: "var(--violet)" },
  { key: "cv", label: "Göndərilib", color: "var(--info)" },
  { key: "interview", label: "Müsahibə", color: "var(--ok)" },
  { key: "offer", label: "Təklif", color: "var(--warn)" },
];

const loading = ref(true);
const error = ref("");
const summary = ref<ApplicationsSummary | null>(null);
const root = ref<HTMLElement | null>(null);
const lineEls = ref<HTMLElement[]>([]);
const lineDist = ref<number[]>([]);
let observer: ResizeObserver | null = null;

function stageCount(key: StageKey): number {
  const counts = summary.value?.by_status || {};
  if (key === "starred") return summary.value?.starred || 0;
  if (key === "interview") return (counts.interview || 0) + (counts.reply || 0);
  return counts[key] || 0;
}

const stageRows = computed(() =>
  STAGES.map((stage) => ({ ...stage, count: stageCount(stage.key) })),
);
const total = computed(() => stageRows.value.reduce((sum, stage) => sum + stage.count, 0));
const segments = computed(() => stageRows.value.filter((stage) => stage.count > 0));

function setLine(el: Element | null, index: number) {
  if (el) lineEls.value[index] = el as HTMLElement;
}

function measure() {
  lineDist.value = STAGES.slice(0, -1).map((_, index) => {
    const width = lineEls.value[index]?.clientWidth || 20;
    return Math.max(8, width - 6);
  });
}

async function load() {
  loading.value = summary.value === null;
  error.value = "";
  try {
    summary.value = await getApplicationsSummary();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Müraciət xülasəsi yüklənmədi";
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  observer = new ResizeObserver(measure);
  if (root.value) observer.observe(root.value);
  window.addEventListener("resize", measure);
  void load();
});

onUnmounted(() => {
  observer?.disconnect();
  window.removeEventListener("resize", measure);
});

watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div ref="root" class="pipe-widget">
    <div v-if="loading" class="pipe-skeleton" aria-busy="true">
      <span class="sr-only">Müraciət boru xətti yüklənir…</span>
      <div class="pipe-skel-flow">
        <template v-for="n in 5" :key="n">
          <div class="pipe-skel-node">
            <div class="sk sk-big"></div>
            <div class="sk sk-line w80"></div>
          </div>
          <div v-if="n < 5" class="sk sk-flow"></div>
        </template>
      </div>
      <div class="sk sk-line w60"></div>
    </div>

    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>

    <div v-else-if="!summary || total === 0" class="widget-empty">
      <AppIcon name="clipboard" :size="24" />
      <b>Hələ müraciət statusu yoxdur</b>
      <p>Elanlarda status seçəndə müraciət boru xətti burada dolacaq.</p>
    </div>

    <template v-else>
      <div class="pipe-flow">
        <template v-for="(stage, index) in stageRows" :key="stage.key">
          <div class="pipe-node">
            <b
              class="pipe-num"
              :style="{
                color:
                  index === 0
                    ? 'var(--ac)'
                    : index === stageRows.length - 1
                      ? 'var(--tx3)'
                      : 'var(--tx)',
              }"
              >{{ stage.count }}</b
            >
            <small>{{ stage.label }}</small>
          </div>
          <div
            v-if="index < stageRows.length - 1"
            :ref="(el) => setLine(el as Element | null, index)"
            class="pipe-line"
            aria-hidden="true"
          >
            <i
              v-for="dot in 3"
              :key="dot"
              :style="{
                '--k': dot - 1,
                '--dist': `${lineDist[index] ?? 20}px`,
                background: stage.color,
              }"
            ></i>
          </div>
        </template>
      </div>

      <div v-if="segments.length" class="pipe-seg" aria-hidden="true">
        <i
          v-for="segment in segments"
          :key="segment.key"
          :style="{ flex: `${segment.count} 1 0`, background: segment.color }"
        ></i>
      </div>

      <p class="pipe-foot">
        {{ summary.applied }} müraciət · {{ stageCount("interview") }} müsahibə ·
        {{ summary.response_rate }}% cavab
      </p>
    </template>
  </div>
</template>
