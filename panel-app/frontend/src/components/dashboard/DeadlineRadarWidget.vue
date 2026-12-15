<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import {
  DEADLINE_CATEGORIES,
  useDeadlineBoard,
  type DeadlineCategory,
  type DeadlineEvent,
} from "@/composables/useDeadlineBoard";
import { useSettings } from "@/composables/useSettings";
import { formatDateLong } from "@/lib/dates";

const props = defineProps<{ dataVersion?: number }>();

const board = useDeadlineBoard();
const settings = useSettings();

const RADAR_CATEGORIES: DeadlineCategory[] = ["vacancy", "scholarship", "opportunity"];
const visible = reactive<Record<DeadlineCategory, boolean>>({
  vacancy: true,
  scholarship: true,
  opportunity: true,
  reminder: true,
});
const selectedKey = ref("");
const hoveredKey = ref("");
const pulsing = ref<Record<string, boolean>>({});
const reduceMotion = ref(false);

const radarEvents = computed(() =>
  board.events.value
    .filter(
      (event) => DEADLINE_CATEGORIES[event.category].radar && event.days >= 0 && event.days <= 90,
    )
    .sort((a, b) => a.days - b.days || a.title.localeCompare(b.title)),
);
const counts = computed(() => {
  const result: Record<DeadlineCategory, number> = {
    vacancy: 0,
    scholarship: 0,
    opportunity: 0,
    reminder: 0,
  };
  for (const event of radarEvents.value) result[event.category] += 1;
  return result;
});
const filteredEvents = computed(() => radarEvents.value.filter((event) => visible[event.category]));
const nearest = computed(() => filteredEvents.value[0] || null);
const activeEvent = computed(() => {
  const list = filteredEvents.value;
  return list.find((event) => event.key === selectedKey.value) || list[0] || null;
});
const listEvents = computed(() => filteredEvents.value.slice(0, 5));

function hashAngle(key: string): number {
  let hash = 2166136261;
  for (let i = 0; i < key.length; i += 1) {
    hash ^= key.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return ((hash >>> 0) % 3600) / 10 - 180;
}

function radiusFor(days: number): number {
  if (days <= 7) return 40 + (days / 7) * 40;
  if (days <= 30) return 80 + ((days - 7) / 23) * 80;
  return 160 + Math.min(1, (days - 30) / 60) * 80;
}

type RadarPoint = DeadlineEvent & {
  angleDeg: number;
  x: number;
  y: number;
  color: string;
};

const points = computed<RadarPoint[]>(() =>
  filteredEvents.value.map((event) => {
    const angleDeg = hashAngle(event.key);
    const rad = (angleDeg * Math.PI) / 180;
    const radius = radiusFor(event.days);
    return {
      ...event,
      angleDeg,
      x: 300 + radius * Math.cos(rad),
      y: 300 + radius * Math.sin(rad),
      color: DEADLINE_CATEGORIES[event.category].color,
    };
  }),
);
const hoveredPoint = computed(
  () => points.value.find((point) => point.key === hoveredKey.value) || null,
);

function tagTone(days: number): "bad" | "warn" | "ok" {
  if (days < 10) return "bad";
  if (days < 21) return "warn";
  return "ok";
}

function dayLabel(days: number): string {
  return days === 0 ? "Bu gün" : `${days} gün`;
}

function toggleCategory(category: DeadlineCategory) {
  visible[category] = !visible[category];
}

function pick(event: RadarPoint) {
  selectedKey.value = event.key;
}

const motionOn = computed(() => settings.animations.value && !reduceMotion.value);

let raf = 0;
let lastTs = 0;
let angle = 0;
const timers = new Map<string, number>();

function ping(key: string) {
  if (!motionOn.value) return;
  pulsing.value[key] = true;
  const existing = timers.get(key);
  if (existing) window.clearTimeout(existing);
  const timer = window.setTimeout(() => {
    pulsing.value[key] = false;
    timers.delete(key);
  }, 1100);
  timers.set(key, timer);
}

function frame(ts: number) {
  if (!lastTs) lastTs = ts;
  const dt = Math.min(64, ts - lastTs);
  lastTs = ts;
  if (motionOn.value && !document.hidden) {
    const prev = angle;
    angle = (angle + dt * 0.04) % 360;
    for (const point of points.value) {
      const target = ((point.angleDeg % 360) + 360) % 360;
      const crossed =
        prev <= angle ? target > prev && target <= angle : target > prev || target <= angle;
      if (crossed) ping(point.key);
    }
  }
  raf = requestAnimationFrame(frame);
}

function startLoop() {
  if (raf) return;
  lastTs = 0;
  raf = requestAnimationFrame(frame);
}

function stopLoop() {
  if (!raf) return;
  cancelAnimationFrame(raf);
  raf = 0;
}

let media: MediaQueryList | null = null;
function onMediaChange() {
  reduceMotion.value = Boolean(media?.matches);
}

function load() {
  void board.ensureLoaded(props.dataVersion ?? 0);
}

onMounted(() => {
  media = window.matchMedia("(prefers-reduced-motion: reduce)");
  reduceMotion.value = media.matches;
  media.addEventListener("change", onMediaChange);
  load();
  startLoop();
});

onUnmounted(() => {
  stopLoop();
  media?.removeEventListener("change", onMediaChange);
  for (const timer of timers.values()) window.clearTimeout(timer);
  timers.clear();
});

watch(
  () => props.dataVersion,
  () => load(),
);
watch(motionOn, (on) => {
  if (on) startLoop();
  else stopLoop();
});
</script>

<template>
  <div class="radar-wrap">
    <div class="radar-head">
      <span class="radar-sub">Yaxın 90 gün · real son tarixlər</span>
      <div class="radar-legend" role="group" aria-label="Radar kateqoriyaları">
        <button
          v-for="category in RADAR_CATEGORIES"
          :key="category"
          type="button"
          class="radar-leg-btn"
          :class="{ off: !visible[category] }"
          :aria-pressed="visible[category]"
          :aria-label="`${DEADLINE_CATEGORIES[category].label}: ${counts[category]} son tarix`"
          @click="toggleCategory(category)"
        >
          <i :style="{ background: DEADLINE_CATEGORIES[category].color }" aria-hidden="true"></i>
          {{ DEADLINE_CATEGORIES[category].label }}
          <small>{{ counts[category] }}</small>
        </button>
      </div>
    </div>

    <div
      v-if="board.loading.value && !board.events.value.length"
      class="radar-skeleton"
      aria-busy="true"
    >
      <span class="sr-only">Son tarixlər radarı yüklənir…</span>
      <div class="sk sk-circle"></div>
      <div class="radar-skel-col">
        <div class="sk sk-line w40"></div>
        <div class="sk sk-big"></div>
        <div class="sk sk-line w70"></div>
        <div class="sk sk-line w55"></div>
        <div class="sk sk-line w65"></div>
      </div>
    </div>

    <div
      v-else-if="board.error.value && !board.events.value.length"
      class="widget-error"
      role="alert"
    >
      <AppIcon name="cloud" :size="22" />
      <p>{{ board.error.value }}</p>
      <BaseButton size="sm" icon="refresh" @click="board.retry()">Yenidən cəhd et</BaseButton>
    </div>

    <div v-else-if="!radarEvents.length" class="widget-empty">
      <AppIcon name="calendar" :size="24" />
      <b>Yaxın 90 gündə son tarix yoxdur</b>
      <p>Son tarixi olan aktiv elan və ya fürsət əlavə olunanda burada görünəcək.</p>
    </div>

    <div v-else class="radar-body">
      <div class="radar-svg-wrap">
        <svg
          viewBox="0 0 600 600"
          role="img"
          aria-label="Son tarixlər radarı: yaxın imkanlar mərkəzə yaxın göstərilir"
        >
          <circle cx="300" cy="300" r="285" class="radar-ring-outer" />
          <g class="radar-ticks" aria-hidden="true">
            <line
              v-for="tick in 72"
              :key="tick"
              :x1="300 + 285 * Math.cos(((tick - 1) * Math.PI) / 36)"
              :y1="300 + 285 * Math.sin(((tick - 1) * Math.PI) / 36)"
              :x2="300 + (285 + (tick % 6 === 0 ? 10 : 5)) * Math.cos(((tick - 1) * Math.PI) / 36)"
              :y2="300 + (285 + (tick % 6 === 0 ? 10 : 5)) * Math.sin(((tick - 1) * Math.PI) / 36)"
            />
          </g>
          <template v-for="(radius, index) in [80, 160, 240]" :key="radius">
            <circle cx="300" cy="300" :r="radius" class="radar-ring" />
            <text x="306" :y="300 - radius + 14" class="radar-ring-label">
              {{ ["7 gün", "30 gün", "90 gün"][index] }}
            </text>
          </template>
          <path d="M15 300H585M300 15V585" class="radar-cross" aria-hidden="true" />
          <g class="radar-sweep" aria-hidden="true">
            <path
              v-for="j in 4"
              :key="j"
              :d="`M300 300L${300 + 285 * Math.cos((-j * 10 * Math.PI) / 180)} ${
                300 + 285 * Math.sin((-j * 10 * Math.PI) / 180)
              }A285 285 0 0 1 ${
                300 + 285 * Math.cos((-(j - 1) * 10 * Math.PI) / 180)
              } ${300 + 285 * Math.sin((-(j - 1) * 10 * Math.PI) / 180)}Z`"
              fill="var(--ac)"
              :opacity="Math.max(0.04, 0.26 - (j - 1) * 0.07)"
            />
            <line x1="300" y1="300" x2="585" y2="300" stroke="var(--ac)" stroke-width="1.6" />
          </g>
          <g class="radar-points">
            <g
              v-for="point in points"
              :key="point.key"
              class="radar-dot"
              :class="{ selected: point.key === activeEvent?.key }"
              tabindex="0"
              role="button"
              :aria-label="`${point.title}, ${point.days === 0 ? 'bu gün bitir' : `${point.days} gün qalıb`}, ${DEADLINE_CATEGORIES[point.category].label}`"
              :style="{ color: point.color }"
              @mouseenter="hoveredKey = point.key"
              @mouseleave="hoveredKey = ''"
              @focus="hoveredKey = point.key"
              @blur="hoveredKey = ''"
              @click="pick(point)"
              @keydown.enter.prevent="pick(point)"
              @keydown.space.prevent="pick(point)"
            >
              <circle
                v-if="pulsing[point.key]"
                :cx="point.x"
                :cy="point.y"
                r="7"
                class="radar-ping"
                fill="none"
                :stroke="point.color"
              />
              <circle :cx="point.x" :cy="point.y" r="58" fill="transparent" />
              <circle :cx="point.x" :cy="point.y" r="6" :fill="point.color" />
            </g>
          </g>
        </svg>
        <div
          v-if="hoveredPoint"
          class="radar-tip on"
          :style="{
            left: `${(hoveredPoint.x / 600) * 100}%`,
            top: `${(hoveredPoint.y / 600) * 100}%`,
          }"
          role="tooltip"
        >
          <b>{{ hoveredPoint.title }}</b>
          <span
            >{{ hoveredPoint.days === 0 ? "Bu gün bitir" : `${hoveredPoint.days} gün qalıb` }} ·
            {{ DEADLINE_CATEGORIES[hoveredPoint.category].label }}</span
          >
        </div>
      </div>

      <div class="radar-col">
        <template v-if="activeEvent">
          <div class="radar-nearest">
            <small>Ən yaxın son tarix</small>
            <div class="radar-count">
              <b>{{ activeEvent.days === 0 ? "Bu gün" : activeEvent.days }}</b>
              <span v-if="activeEvent.days > 0">gün</span>
            </div>
            <div class="radar-title">{{ activeEvent.title }}</div>
            <small class="radar-meta">
              {{ activeEvent.org ? `${activeEvent.org} · ` : ""
              }}{{ formatDateLong(activeEvent.date) }} ·
              {{ DEADLINE_CATEGORIES[activeEvent.category].label }}
            </small>
          </div>
        </template>
        <p v-else class="note">Seçilmiş kateqoriyalarda son tarix yoxdur.</p>

        <div v-if="listEvents.length" class="radar-list">
          <button
            v-for="event in listEvents"
            :key="event.key"
            type="button"
            class="radar-list-row"
            :class="{ active: event.key === activeEvent?.key }"
            @click="selectedKey = event.key"
          >
            <i
              :style="{ background: DEADLINE_CATEGORIES[event.category].color }"
              aria-hidden="true"
            ></i>
            <span>{{ event.title }}</span>
            <b class="tag" :class="tagTone(event.days)">{{ dayLabel(event.days) }}</b>
          </button>
        </div>
        <p v-if="nearest" class="note radar-foot">
          {{ radarEvents.length }} real son tarix · ən yaxını {{ formatDateLong(nearest.date) }}
        </p>
      </div>
    </div>
  </div>
</template>
