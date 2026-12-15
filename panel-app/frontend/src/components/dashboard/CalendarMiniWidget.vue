<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import {
  DEADLINE_CATEGORIES,
  useDeadlineBoard,
  type DeadlineEvent,
} from "@/composables/useDeadlineBoard";
import { formatDateLong, formatMonthYear } from "@/lib/dates";

const props = defineProps<{ dataVersion?: number }>();

const WEEKDAYS = ["B.e", "Ç.a", "Ç", "C.a", "C", "Ş", "B"];
const MONTHS_SHORT = [
  "yan",
  "fev",
  "mar",
  "apr",
  "may",
  "iyn",
  "iyl",
  "avq",
  "sen",
  "okt",
  "noy",
  "dek",
];

const board = useDeadlineBoard();
const now = ref(new Date());

const year = computed(() => now.value.getFullYear());
const month = computed(() => now.value.getMonth());
const monthPrefix = computed(() => `${year.value}-${String(month.value + 1).padStart(2, "0")}`);
const monthEvents = computed(() =>
  board.events.value
    .filter((event) => event.date.startsWith(monthPrefix.value))
    .sort((a, b) => a.date.localeCompare(b.date) || a.title.localeCompare(b.title)),
);
const eventsByDay = computed(() => {
  const map = new Map<number, DeadlineEvent[]>();
  for (const event of monthEvents.value) {
    const day = Number(event.date.slice(8, 10));
    const list = map.get(day) || [];
    list.push(event);
    map.set(day, list);
  }
  return map;
});

const leading = computed(() => {
  const weekday = new Date(year.value, month.value, 1).getDay();
  return (weekday + 6) % 7;
});
const daysInMonth = computed(() => new Date(year.value, month.value + 1, 0).getDate());
const todayDate = computed(() => {
  const current = new Date();
  return current.getFullYear() === year.value && current.getMonth() === month.value
    ? current.getDate()
    : -1;
});
const monthTitle = computed(() => formatMonthYear(new Date(year.value, month.value, 1)));

const listEvents = computed(() => monthEvents.value.slice(0, 5));

function dayAria(day: number): string {
  const date = new Date(year.value, month.value, day);
  const count = eventsByDay.value.get(day)?.length || 0;
  return `${formatDateLong(date)}${count ? `, ${count} tədbir` : ""}`;
}

function shortDate(event: DeadlineEvent): string {
  const day = Number(event.date.slice(8, 10));
  return `${day} ${MONTHS_SHORT[Number(event.date.slice(5, 7)) - 1]}`;
}

function load() {
  void board.ensureLoaded(props.dataVersion ?? 0);
}

onMounted(() => {
  now.value = new Date();
  load();
});

watch(
  () => props.dataVersion,
  () => {
    now.value = new Date();
    load();
  },
);
</script>

<template>
  <div class="cal-mini">
    <div
      v-if="board.loading.value && !board.events.value.length"
      class="cal-skeleton"
      aria-busy="true"
    >
      <span class="sr-only">Təqvim yüklənir…</span>
      <div class="sk sk-line w40"></div>
      <div class="cal-skel-grid">
        <div v-for="n in 35" :key="n" class="sk sk-cal-cell"></div>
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

    <template v-else>
      <div class="cal-head">
        <b>{{ monthTitle }}</b>
        <span>yaxın tarixlər</span>
      </div>
      <div class="cal-grid" role="grid" :aria-label="`${monthTitle} təqvimi`">
        <div v-for="weekday in WEEKDAYS" :key="weekday" class="cal-weekday" role="columnheader">
          {{ weekday }}
        </div>
        <div
          v-for="blank in leading"
          :key="`blank-${blank}`"
          class="cal-cell empty"
          role="gridcell"
          aria-hidden="true"
        ></div>
        <div
          v-for="day in daysInMonth"
          :key="day"
          class="cal-cell"
          :class="{
            ev: eventsByDay.has(day),
            td: day === todayDate,
          }"
          role="gridcell"
          :aria-label="dayAria(day)"
          :title="eventsByDay.get(day)?.[0]?.title || ''"
        >
          {{ day }}
        </div>
      </div>

      <div v-if="listEvents.length" class="cal-events">
        <div v-for="event in listEvents" :key="event.key" class="cal-event">
          <span class="tag ok">{{ shortDate(event) }}</span>
          <span class="cal-event-title">{{ event.title }}</span>
          <i
            :style="{ background: DEADLINE_CATEGORIES[event.category].color }"
            :title="DEADLINE_CATEGORIES[event.category].label"
            aria-hidden="true"
          ></i>
        </div>
      </div>
      <p v-else class="note cal-empty">Bu ay üçün son tarix yoxdur.</p>
    </template>
  </div>
</template>
