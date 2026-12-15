<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { getItems, getOpportunities, getReminders } from "@/api/client";
import { STATIC_MODE } from "@/api/static";
import type { Item, Opportunity } from "@/types";
import {
  AZ_WEEKDAYS_SHORT,
  addDays,
  dateKey,
  monthLabel,
  monthMatrix,
  parseDay,
  startOfWeek,
} from "@/lib/calendar";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();
const isStatic = STATIC_MODE;

type CalEvent = {
  id: string;
  date: string;
  title: string;
  meta: string;
  category: "application" | "reminder" | "deadline";
  time?: string;
  url?: string;
};

const loading = ref(false);
const error = ref("");
const events = ref<CalEvent[]>([]);
const mode = ref<"month" | "week" | "agenda">("month");
const cursor = ref(new Date());
const selectedDay = ref(dateKey(new Date()));

const CATEGORY_LABELS: Record<CalEvent["category"], string> = {
  application: "Elan son tarixi",
  reminder: "Xatırlatma",
  deadline: "Proqram son tarixi",
};

const eventsByDate = computed(() => {
  const map = new Map<string, CalEvent[]>();
  for (const event of events.value) {
    if (!map.has(event.date)) map.set(event.date, []);
    map.get(event.date)!.push(event);
  }
  for (const list of map.values()) {
    list.sort((a, b) => a.title.localeCompare(b.title));
  }
  return map;
});

const monthDays = computed(() => monthMatrix(cursor.value.getFullYear(), cursor.value.getMonth()));
const weekDays = computed(() => {
  const start = startOfWeek(cursor.value);
  return Array.from({ length: 7 }, (_, i) => addDays(start, i));
});
const upcoming = computed(() =>
  [...events.value]
    .filter((event) => event.date >= selectedDay.value)
    .sort((a, b) => (a.date + (a.time || "")).localeCompare(b.date + (b.time || "")))
    .slice(0, 40),
);
const selectedEvents = computed(() => eventsByDate.value.get(selectedDay.value) || []);
const periodTitle = computed(() => {
  if (mode.value === "week") {
    const start = weekDays.value[0];
    const end = weekDays.value[6];
    return `${start.getDate()} ${monthLabel(start.getFullYear(), start.getMonth())} — ${end.getDate()} ${monthLabel(end.getFullYear(), end.getMonth())}`;
  }
  return monthLabel(cursor.value.getFullYear(), cursor.value.getMonth());
});

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const [jobs, education, reminders, items] = await Promise.all([
      getOpportunities("job").catch(() => [] as Opportunity[]),
      getOpportunities("education").catch(() => [] as Opportunity[]),
      isStatic ? Promise.resolve({ items: [] }) : getReminders(false).catch(() => ({ items: [] })),
      getItems("all", "", { limit: 500 }).catch(() => [] as Item[]),
    ]);
    const list: CalEvent[] = [];
    for (const opp of [...jobs, ...education]) {
      const day = parseDay(opp.deadline);
      if (!day) continue;
      list.push({
        id: `opp-${opp.id}`,
        date: dateKey(day),
        title: opp.title,
        meta: opp.organization,
        category: "deadline",
        url: opp.official_url,
      });
    }
    for (const reminder of reminders.items || []) {
      const day = parseDay(reminder.due_at);
      if (!day) continue;
      list.push({
        id: `rem-${reminder.id}`,
        date: dateKey(day),
        title: reminder.title,
        meta: "Xatırlatma",
        category: "reminder",
        time: reminder.due_at.slice(11, 16),
      });
    }
    for (const item of items) {
      const day = parseDay(item.deadline);
      if (!day) continue;
      list.push({
        id: `item-${item.uid}`,
        date: dateKey(day),
        title: item.title,
        meta: item.company || item.source,
        category: "application",
        url: item.url,
      });
    }
    events.value = list;
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Təqvim yüklənmədi";
  } finally {
    loading.value = false;
  }
}

function shift(direction: -1 | 1) {
  const next = new Date(
    cursor.value.getFullYear(),
    cursor.value.getMonth(),
    cursor.value.getDate(),
  );
  if (mode.value === "month") next.setMonth(next.getMonth() + direction);
  else if (mode.value === "week") next.setDate(next.getDate() + direction * 7);
  else next.setDate(next.getDate() + direction * 14);
  cursor.value = next;
}

function goToday() {
  const now = new Date();
  cursor.value = now;
  selectedDay.value = dateKey(now);
}

function openDay(date: string) {
  selectedDay.value = date;
}

onMounted(load);
watch(() => props.dataVersion, load);
</script>

<template>
  <section class="calendar-view">
    <div class="section-head">
      <div>
        <span class="eyebrow">SON TARİXLƏR VƏ XATIRLATMALAR</span>
        <h2>Təqvim</h2>
      </div>
      <div class="section-head-right">
        <div class="view-switch" role="group" aria-label="Təqvim görünüşü">
          <button
            v-for="option in ['month', 'week', 'agenda'] as const"
            :key="option"
            type="button"
            class="view-btn"
            :class="{ on: mode === option }"
            :aria-pressed="mode === option"
            @click="mode = option"
          >
            {{ option === "month" ? "Ay" : option === "week" ? "Həftə" : "Agenda" }}
          </button>
        </div>
        <a v-if="!isStatic" class="ui-btn ui-btn-secondary ui-btn-sm" href="/api/calendar.ics">
          <AppIcon name="download" :size="14" /> .ics
        </a>
      </div>
    </div>

    <div class="calendar-toolbar">
      <BaseButton
        size="sm"
        variant="ghost"
        icon="chevronLeft"
        aria-label="Əvvəlki"
        @click="shift(-1)"
      />
      <BaseButton size="sm" @click="goToday">Bugün</BaseButton>
      <BaseButton
        size="sm"
        variant="ghost"
        icon="chevronRight"
        aria-label="Növbəti"
        @click="shift(1)"
      />
      <b class="calendar-title">{{ periodTitle }}</b>
      <span class="calendar-legend">
        <i class="cat-deadline" /> Proqram <i class="cat-application" /> Elan
        <i class="cat-reminder" /> Xatırlatma
      </span>
    </div>

    <p v-if="loading" class="state">Yüklənir…</p>
    <div v-else-if="error" class="state error">
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>

    <template v-else>
      <div v-if="mode === 'month'" class="panel calendar-panel">
        <div class="cal-weekdays">
          <span v-for="day in AZ_WEEKDAYS_SHORT" :key="day">{{ day }}</span>
        </div>
        <div class="cal-month">
          <button
            v-for="day in monthDays"
            :key="dateKey(day)"
            type="button"
            class="cal-cell"
            :class="{
              other: day.getMonth() !== cursor.getMonth(),
              today: dateKey(day) === dateKey(new Date()),
              selected: dateKey(day) === selectedDay,
            }"
            @click="openDay(dateKey(day))"
          >
            <span class="cal-daynum">{{ day.getDate() }}</span>
            <span
              v-for="event in (eventsByDate.get(dateKey(day)) || []).slice(0, 2)"
              :key="event.id"
              class="cal-event"
              :class="`cat-${event.category}`"
              :title="event.title"
            >
              {{ event.title }}
            </span>
            <small v-if="(eventsByDate.get(dateKey(day)) || []).length > 2" class="cal-more">
              +{{ (eventsByDate.get(dateKey(day)) || []).length - 2 }}
            </small>
          </button>
        </div>
        <div class="cal-day-panel">
          <h3>{{ selectedDay }} — {{ selectedEvents.length }} tədbir</h3>
          <p v-if="!selectedEvents.length" class="note">Bu gün üçün tədbir yoxdur.</p>
          <ul v-else class="cal-event-list">
            <li v-for="event in selectedEvents" :key="event.id" :class="`cat-${event.category}`">
              <span class="cal-dot" />
              <span class="cal-event-main">
                <b>{{ event.title }}</b>
                <small>{{ CATEGORY_LABELS[event.category] }} · {{ event.meta }}</small>
              </span>
              <a
                v-if="event.url"
                :href="safeUrl(event.url)"
                target="_blank"
                rel="noopener noreferrer"
                :aria-label="event.title + ' aç'"
              >
                <AppIcon name="arrowUpRight" :size="14" />
              </a>
            </li>
          </ul>
        </div>
      </div>

      <div v-else-if="mode === 'week'" class="panel calendar-panel">
        <div class="cal-week">
          <div v-for="day in weekDays" :key="dateKey(day)" class="cal-week-col">
            <div class="cal-week-head" :class="{ today: dateKey(day) === dateKey(new Date()) }">
              <span>{{ AZ_WEEKDAYS_SHORT[(day.getDay() + 6) % 7] }}</span>
              <b>{{ day.getDate() }}</b>
            </div>
            <div class="cal-week-list">
              <a
                v-for="event in eventsByDate.get(dateKey(day)) || []"
                :key="event.id"
                class="cal-week-event"
                :class="`cat-${event.category}`"
                :href="event.url ? safeUrl(event.url) : undefined"
                :target="event.url ? '_blank' : undefined"
                rel="noopener noreferrer"
                :title="event.title + ' · ' + event.meta"
              >
                <b>{{ event.title }}</b>
                <small v-if="event.time">{{ event.time }}</small>
              </a>
              <p v-if="!(eventsByDate.get(dateKey(day)) || []).length" class="note">—</p>
            </div>
          </div>
        </div>
      </div>

      <div v-else class="panel calendar-panel">
        <p v-if="!upcoming.length" class="note">Gələcək tədbir yoxdur.</p>
        <ul v-else class="cal-agenda">
          <li v-for="event in upcoming" :key="event.id" :class="`cat-${event.category}`">
            <span class="cal-agenda-date"
              >{{ event.date }}<template v-if="event.time"> {{ event.time }}</template></span
            >
            <span class="cal-event-main">
              <b>{{ event.title }}</b>
              <small>{{ CATEGORY_LABELS[event.category] }} · {{ event.meta }}</small>
            </span>
            <a
              v-if="event.url"
              :href="safeUrl(event.url)"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="event.title + ' aç'"
            >
              <AppIcon name="arrowUpRight" :size="14" />
            </a>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>
