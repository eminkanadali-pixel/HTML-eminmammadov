<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { getItems, getOpportunities, getReminders } from "@/api/client";
import { itemDeadlineInfo } from "@/lib/dates";
import type { Item } from "@/types";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();

type FocusEntry = {
  key: string;
  title: string;
  meta: string;
  tone: "danger" | "warn" | "info";
  url?: string;
};

const loading = ref(true);
const error = ref("");
const entries = ref<FocusEntry[]>([]);

async function load() {
  loading.value = entries.value.length === 0;
  error.value = "";
  try {
    const [jobs, edu, reminders, newItems] = await Promise.all([
      getOpportunities("job"),
      getOpportunities("education"),
      getReminders(false).catch(() => ({ items: [] })),
      getItems("all", "", { onlyNew: true, limit: 4 }).catch(() => [] as Item[]),
    ]);
    const list: { score: number; entry: FocusEntry }[] = [];
    for (const opp of [...jobs, ...edu]) {
      const info = itemDeadlineInfo(opp.deadline);
      if (info.days === null || info.days < 0 || info.days > 7) continue;
      list.push({
        score: info.days === 0 ? 200 : 120 - info.days * 6,
        entry: {
          key: `opp-${opp.id}`,
          title: opp.title,
          meta: `${opp.organization} · ${info.label}`,
          tone: info.tone === "urgent" ? "danger" : info.tone === "soon" ? "warn" : "info",
          url: opp.official_url,
        },
      });
    }
    for (const reminder of reminders.items || []) {
      if (reminder.done) continue;
      const day = itemDeadlineInfo(reminder.due_at);
      if (day.days === null || day.days > 7) continue;
      const overdue = (day.days ?? 0) < 0;
      list.push({
        score: overdue ? 240 : day.days === 0 ? 190 : 110 - (day.days || 0) * 5,
        entry: {
          key: `rem-${reminder.id}`,
          title: reminder.title,
          meta: `Xatırlatma · ${reminder.due_at}${overdue ? " · gecikib" : ""}`,
          tone: overdue || day.days === 0 ? "danger" : "warn",
        },
      });
    }
    for (const item of newItems.slice(0, 3)) {
      list.push({
        score: 40,
        entry: {
          key: `item-${item.uid}`,
          title: item.title,
          meta: `Yeni elan · ${item.company || item.source}`,
          tone: "info",
          url: item.url,
        },
      });
    }
    list.sort((a, b) => b.score - a.score);
    entries.value = list.slice(0, 5).map((entry) => entry.entry);
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Təcili işlər yüklənmədi";
  } finally {
    loading.value = false;
  }
}

const hasEntries = computed(() => entries.value.length > 0);
onMounted(load);
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="widget-body">
    <div v-if="loading" class="ws-skel" aria-busy="true">
      <span class="sr-only">Təcili işlər yüklənir…</span>
      <div v-for="n in 3" :key="n" class="ws-skel-row">
        <div class="sk sk-dot"></div>
        <div class="ws-skel-col">
          <div class="sk sk-line w80"></div>
          <div class="sk sk-line w55"></div>
        </div>
      </div>
    </div>
    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <div v-else-if="!hasEntries" class="widget-empty">
      <AppIcon name="clipboard" :size="24" />
      <b>Bu gün üçün təcili iş yoxdur</b>
      <p>Yeni elanlar və yaxın son tarixlər burada görünəcək.</p>
    </div>
    <ul v-else class="focus-list">
      <li
        v-for="entry in entries"
        :key="entry.key"
        class="focus-item"
        :class="`focus-${entry.tone}`"
      >
        <span class="focus-dot" aria-hidden="true"></span>
        <span class="focus-main">
          <b>{{ entry.title }}</b>
          <small>{{ entry.meta }}</small>
        </span>
        <a
          v-if="entry.url"
          :href="entry.url"
          target="_blank"
          rel="noopener noreferrer"
          class="focus-link"
          :aria-label="entry.title + ' aç'"
        >
          <AppIcon name="arrowUpRight" :size="14" />
        </a>
      </li>
    </ul>
  </div>
</template>
