<script setup lang="ts">
import type { Item } from "@/types";
import { safeUrl } from "@/lib/url";

defineProps<{ item: Item; starred: boolean; status?: string; read?: boolean }>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
}>();

const labels: Record<string, string> = {
  "": "📋 Müraciət",
  cv: "CV göndərdim",
  reply: "Cavab gəldi",
  interview: "Müsahibə",
  no: "İmtina",
};

const kindLabels: Record<string, string> = {
  jobs_az: "İş · AZ",
  jobs_remote: "Remote",
  news_az: "Xəbər · AZ",
  news_tech: "Texno",
  learning: "Öyrənmə",
  places: "Məkan",
  all: "Bütün",
};
</script>

<template>
  <article class="card item-card" :data-uid="item.uid" :class="{ read: read }">
    <div class="card-top">
      <span class="kind">{{ kindLabels[item.kind] || item.kind.replace("_", " ") }}</span>
      <span class="date">{{ item.published || "—" }}</span>
    </div>
    <h3>
      <a
        :href="safeUrl(item.url)"
        target="_blank"
        rel="noopener noreferrer"
        @click="emit('mark-read', item)"
      >
        {{ item.title }}
      </a>
    </h3>
    <p class="meta">
      <span>{{ item.company || item.source }}</span>
      <span v-if="item.location">· {{ item.location }}</span>
      <span v-if="item.salary">· {{ item.salary }}</span>
    </p>
    <div class="actions">
      <a :href="safeUrl(item.source_url || item.url)" target="_blank" rel="noopener noreferrer">
        Mənbə ↗
      </a>
      <div class="action-buttons">
        <button class="status-btn" :class="{ on: status }" @click="emit('cycle-status', item)">
          {{ labels[status || ""] || labels[""] }}
        </button>
        <button class="star" :class="{ on: starred }" @click="emit('toggle-star', item)">
          {{ starred ? "★" : "☆" }}
        </button>
      </div>
    </div>
  </article>
</template>
