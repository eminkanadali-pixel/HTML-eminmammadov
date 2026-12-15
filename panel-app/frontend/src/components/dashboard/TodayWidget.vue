<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import {
  DEADLINE_CATEGORIES,
  useDeadlineBoard,
  type DeadlineEvent,
} from "@/composables/useDeadlineBoard";
import { useSettings } from "@/composables/useSettings";
import { formatDateLong } from "@/lib/dates";

const props = defineProps<{ dataVersion?: number }>();

const STORAGE_KEY = "panel2_today_done_v1";
const CIRCUMFERENCE = 2 * Math.PI * 42;
const board = useDeadlineBoard();
const settings = useSettings();
const reduceMotion = ref(false);
const doneMap = ref<Record<string, boolean>>({});

function todayKey(): string {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

const day = ref(todayKey());

function loadDone() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw) as { day?: string; keys?: string[] };
    if (parsed.day === day.value && Array.isArray(parsed.keys)) {
      doneMap.value = Object.fromEntries(parsed.keys.map((key) => [key, true]));
    } else {
      doneMap.value = {};
    }
  } catch {
    doneMap.value = {};
  }
}

function saveDone() {
  try {
    const keys = Object.keys(doneMap.value).filter((key) => doneMap.value[key]);
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ day: day.value, keys }));
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

const tasks = computed(() =>
  board.events.value
    .filter((event) => event.days >= 0 && event.days <= 21)
    .sort(
      (a, b) => a.days - b.days || a.date.localeCompare(b.date) || a.title.localeCompare(b.title),
    )
    .slice(0, 5),
);

const doneCount = computed(() => tasks.value.filter((task) => doneMap.value[task.key]).length);
const progressDash = computed(() => {
  const total = tasks.value.length || 1;
  return `${(doneCount.value / total) * CIRCUMFERENCE} ${CIRCUMFERENCE}`;
});

function toneFor(days: number): "bad" | "warn" | "ok" {
  if (days <= 3) return "bad";
  if (days <= 7) return "warn";
  return "ok";
}

function labelFor(days: number): string {
  return days === 0 ? "Bu gün" : `${days} gün`;
}

function metaFor(task: DeadlineEvent): string {
  const parts: string[] = [];
  if (task.org) parts.push(task.org);
  parts.push(DEADLINE_CATEGORIES[task.category].label);
  parts.push(formatDateLong(task.date) + (task.time ? `, ${task.time}` : ""));
  return parts.join(" · ");
}

const motionOn = computed(() => settings.animations.value && !reduceMotion.value);

function burst(x: number, y: number, big = false) {
  if (!motionOn.value || typeof document === "undefined") return;
  const colors = ["var(--ac)", "var(--warn)", "var(--info)", "var(--bad)", "#fff"];
  const count = big ? 18 : 10;
  for (let i = 0; i < count; i += 1) {
    const particle = document.createElement("i");
    particle.className = "task-burst";
    const angle = Math.random() * Math.PI * 2;
    const distance = (big ? 90 : 32) + Math.random() * (big ? 160 : 36);
    const size = 4 + Math.random() * 4;
    particle.style.cssText = `left:${x}px;top:${y}px;width:${size}px;height:${size}px;background:${colors[i % colors.length]}`;
    document.body.appendChild(particle);
    const animation = particle.animate(
      [
        { transform: "translate(0, 0) rotate(0deg)", opacity: 1 },
        {
          transform: `translate(${Math.cos(angle) * distance}px, ${Math.sin(angle) * distance + (big ? 90 : 18)}px) rotate(${Math.random() * 420}deg)`,
          opacity: 0,
        },
      ],
      { duration: (big ? 1200 : 600) + Math.random() * 300, easing: "cubic-bezier(.15,.7,.3,1)" },
    );
    animation.onfinish = () => particle.remove();
  }
}

function toggleTask(task: DeadlineEvent, event: MouseEvent) {
  const next = !doneMap.value[task.key];
  doneMap.value = { ...doneMap.value, [task.key]: next };
  saveDone();
  if (next) {
    const target = event.currentTarget as HTMLElement | null;
    const box = target?.querySelector(".task-cb")?.getBoundingClientRect();
    if (box) {
      const allDone = tasks.value.every((item) => doneMap.value[item.key]);
      burst(box.left + box.width / 2, box.top + box.height / 2, allDone);
    }
  }
}

function load() {
  void board.ensureLoaded(props.dataVersion ?? 0);
}

let media: MediaQueryList | null = null;
function onMediaChange() {
  reduceMotion.value = Boolean(media?.matches);
}

onMounted(() => {
  media = window.matchMedia("(prefers-reduced-motion: reduce)");
  reduceMotion.value = media.matches;
  media.addEventListener("change", onMediaChange);
  loadDone();
  load();
});

onUnmounted(() => {
  media?.removeEventListener("change", onMediaChange);
});

watch(
  () => props.dataVersion,
  () => {
    day.value = todayKey();
    loadDone();
    load();
  },
);
</script>

<template>
  <div class="today-widget">
    <div
      v-if="board.loading.value && !board.events.value.length"
      class="today-skeleton"
      aria-busy="true"
    >
      <span class="sr-only">Bu gün siyahısı yüklənir…</span>
      <div class="today-skel-head">
        <div class="sk sk-circle-sm"></div>
        <div class="today-skel-col">
          <div class="sk sk-line w40"></div>
          <div class="sk sk-line w65"></div>
        </div>
      </div>
      <div v-for="n in 3" :key="n" class="today-skel-row">
        <div class="sk sk-check"></div>
        <div class="today-skel-col">
          <div class="sk sk-line w80"></div>
          <div class="sk sk-line w50"></div>
        </div>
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

    <div v-else-if="!tasks.length" class="widget-empty">
      <AppIcon name="clipboard" :size="24" />
      <b>Bu gün üçün təcili iş yoxdur</b>
      <p>Yaxın 21 gündə son tarix və ya xatırlatma yoxdur.</p>
    </div>

    <template v-else>
      <div class="today-progress">
        <svg
          viewBox="0 0 100 100"
          role="img"
          :aria-label="`${doneCount}/${tasks.length} iş görülüb`"
        >
          <circle class="today-ring-bg" cx="50" cy="50" r="42" />
          <circle class="today-ring-fg" cx="50" cy="50" r="42" :stroke-dasharray="progressDash" />
        </svg>
        <div>
          <b>{{ doneCount }}/{{ tasks.length }}</b>
          <small>bugünkü işlər</small>
        </div>
      </div>

      <div class="today-list">
        <button
          v-for="task in tasks"
          :key="task.key"
          type="button"
          class="task-row"
          :class="{ done: doneMap[task.key] }"
          :aria-pressed="Boolean(doneMap[task.key])"
          @click="toggleTask(task, $event)"
        >
          <span class="task-cb" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M5 12l5 5L19 7" /></svg>
          </span>
          <span class="task-main">
            <span class="task-title">{{ task.title }}</span>
            <span class="task-meta">{{ metaFor(task) }}</span>
          </span>
          <span class="tag" :class="toneFor(task.days)">{{ labelFor(task.days) }}</span>
        </button>
      </div>
    </template>
  </div>
</template>
