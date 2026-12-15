<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { getDailySummary, getItems, type StatRow } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { formatDateLong, formatRelative } from "@/lib/dates";
import { safeUrl } from "@/lib/url";
import type { Item } from "@/types";

const props = defineProps<{
  dataVersion?: number;
  stats?: StatRow[];
  totalCount?: number;
}>();

type FeedItem = Item & { first_seen?: string };

type FeedRow = {
  uid: string;
  title: string;
  meta: string;
  color: string;
  time: string;
  timestamp: string;
  url: string;
  fresh: boolean;
};

const KIND_META: Record<string, { label: string; color: string }> = {
  jobs_az: { label: "Vakansiya", color: "var(--ac)" },
  jobs_remote: { label: "Remote iş", color: "var(--ac)" },
  news_az: { label: "Xəbər", color: "var(--info)" },
  news_tech: { label: "Texno", color: "var(--info)" },
  learning: { label: "Öyrənmə", color: "var(--ok)" },
  places: { label: "Məkan", color: "var(--violet)" },
  abroad_jobs: { label: "Xaricdə iş", color: "var(--warn)" },
  abroad_education: { label: "Xaricdə təhsil", color: "var(--warn)" },
};

const loading = ref(true);
const error = ref("");
const rows = ref<FeedRow[]>([]);
const newToday = ref<number | null>(null);
const generatedAt = ref("");
const freshKeys = ref<Record<string, boolean>>({});

const knownUids = new Set<string>();
let firstLoad = true;
const timers: number[] = [];

function metaFor(item: Item) {
  return KIND_META[item.kind] || { label: item.kind.replace(/_/g, " "), color: "var(--tx3)" };
}

function toRow(item: FeedItem, fresh: boolean): FeedRow {
  const meta = metaFor(item);
  const org = item.company || item.source || "Mənbə";
  const timestamp = item.first_seen || item.published || "";
  return {
    uid: item.uid,
    title: item.title,
    meta: `${org} · ${meta.label}`,
    color: meta.color,
    time: formatRelative(timestamp),
    timestamp,
    url: item.url || "",
    fresh,
  };
}

function markFresh(key: string) {
  freshKeys.value = { ...freshKeys.value, [key]: true };
  const timer = window.setTimeout(() => {
    const next = { ...freshKeys.value };
    delete next[key];
    freshKeys.value = next;
  }, 1000);
  timers.push(timer);
}

async function load() {
  loading.value = rows.value.length === 0;
  error.value = "";
  try {
    const [items, summary] = await Promise.all([
      getItems("all", "", { limit: 6, sort: "new", diversify: false }) as Promise<FeedItem[]>,
      getDailySummary().catch(() => null),
    ]);
    const freshRows: FeedRow[] = [];
    for (const item of items) {
      const isFresh = !firstLoad && !knownUids.has(item.uid);
      if (isFresh) markFresh(item.uid);
      firstLoad = false;
      knownUids.add(item.uid);
      freshRows.push(toRow(item, isFresh));
    }
    firstLoad = false;
    rows.value = freshRows;
    if (summary) {
      newToday.value = summary.new_today ?? null;
      generatedAt.value = summary.generated_at || "";
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Canlı axın yüklənmədi";
  } finally {
    loading.value = false;
  }
}

const bars = computed(() => {
  const map = new Map<string, number>();
  for (const row of props.stats || []) {
    map.set(row.d, (map.get(row.d) || 0) + row.c);
  }
  const today = new Date();
  const days: { day: string; count: number }[] = [];
  for (let offset = 13; offset >= 0; offset -= 1) {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - offset);
    const pad = (n: number) => String(n).padStart(2, "0");
    const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
    days.push({ day, count: map.get(day) || 0 });
  }
  const max = Math.max(1, ...days.map((entry) => entry.count));
  return days.map((entry) => ({
    day: entry.day,
    count: entry.count,
    height: entry.count === 0 ? 4 : Math.max(12, Math.round((entry.count / max) * 100)),
  }));
});

const updatedLabel = computed(() => {
  if (!generatedAt.value) return "";
  return generatedAt.value.slice(11, 16) || generatedAt.value;
});

onMounted(load);
onUnmounted(() => {
  for (const timer of timers) window.clearTimeout(timer);
});
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="feed-widget">
    <div class="feed-top">
      <span class="feed-source">Ən yeni real qeydlər</span>
      <span v-if="newToday !== null" class="tag ok">bu gün {{ newToday }}</span>
    </div>

    <div v-if="loading" class="feed-skeleton" aria-busy="true">
      <span class="sr-only">Canlı axın yüklənir…</span>
      <div v-for="n in 4" :key="n" class="feed-skel-row">
        <div class="sk sk-dot"></div>
        <div class="feed-skel-col">
          <div class="sk sk-line w80"></div>
          <div class="sk sk-line w55"></div>
        </div>
        <div class="sk sk-line w20"></div>
      </div>
    </div>

    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>

    <div v-else-if="!rows.length" class="widget-empty">
      <AppIcon name="activity" :size="24" />
      <b>Canlı axın boşdur</b>
      <p>Yeni elan və ya xəbər gələndə burada görünəcək.</p>
    </div>

    <template v-else>
      <ul class="feed-list">
        <li
          v-for="row in rows"
          :key="row.uid"
          class="feed-item"
          :class="{ fresh: freshKeys[row.uid] }"
        >
          <i class="feed-dot" :style="{ background: row.color }" aria-hidden="true"></i>
          <div class="feed-main">
            <a
              v-if="safeUrl(row.url)"
              :href="safeUrl(row.url)"
              target="_blank"
              rel="noopener noreferrer"
              class="feed-title"
              >{{ row.title }}</a
            >
            <span v-else class="feed-title">{{ row.title }}</span>
            <span class="feed-meta">{{ row.meta }}</span>
          </div>
          <time :datetime="row.timestamp">{{ freshKeys[row.uid] ? "indi" : row.time }}</time>
        </li>
      </ul>

      <div v-if="bars.length" class="feed-bars" aria-hidden="true">
        <i
          v-for="(bar, index) in bars"
          :key="bar.day"
          :style="{ height: `${bar.height}%`, '--k': index }"
          :title="`${formatDateLong(bar.day)}: ${bar.count} qeyd`"
        ></i>
      </div>
      <div class="feed-foot">
        <span>{{ totalCount ?? 0 }} qeyd</span>
        <span v-if="updatedLabel">Yenilənmə {{ updatedLabel }}</span>
      </div>
    </template>
  </div>
</template>
