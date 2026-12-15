<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { getItems, getNotes, type Note, type StarEntry } from "@/api/client";
import { STATIC_MODE } from "@/api/static";
import type { Item } from "@/types";
import { itemDeadlineInfo } from "@/lib/dates";
import { safeUrl } from "@/lib/url";
import { showToast } from "@/composables/useToast";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{
  starList: StarEntry[];
  starredIds: Set<string>;
  statuses: Record<string, string>;
  dataVersion?: number;
}>();
const emit = defineEmits<{
  (e: "set-status", item: Item, value: string): void;
  (e: "toggle-star", item: Item): void;
}>();

const COLUMNS = [
  { id: "interested", title: "Maraqlı", status: "" },
  { id: "preparing", title: "Hazırlanır", status: "preparing" },
  { id: "cv", title: "Göndərilib", status: "cv" },
  { id: "interview", title: "Müsahibə", status: "interview" },
  { id: "offer", title: "Təklif", status: "offer" },
  { id: "no", title: "Rədd", status: "no" },
] as const;

const STATUS_OPTIONS = [
  { value: "", label: "Maraqlı" },
  { value: "preparing", label: "Hazırlanır" },
  { value: "cv", label: "Göndərilib" },
  { value: "interview", label: "Müsahibə" },
  { value: "offer", label: "Təklif" },
  { value: "no", label: "Rədd" },
];

const loading = ref(false);
const error = ref("");
const statusItems = ref<Item[]>([]);
const notes = ref<Note[]>([]);
const draggedUid = ref("");

function statusOf(item: Item | StarEntry): string {
  const uid = "uid" in item ? item.uid : item.id;
  return props.statuses[uid] || ("status" in item ? item.status || "" : "");
}

function isItem(row: Item | StarEntry): row is Item {
  return "uid" in row;
}

const allItems = computed<Item[]>(() => {
  const map = new Map<string, Item>();
  for (const item of statusItems.value) map.set(item.uid, item);
  for (const entry of props.starList) {
    if (!isItem(entry)) continue;
    if (!map.has(entry.uid)) map.set(entry.uid, entry);
    const item = map.get(entry.uid);
    if (item && props.starredIds.has(entry.uid)) {
      map.set(entry.uid, { ...item, star: "1" });
    }
  }
  return [...map.values()];
});

function columnOf(item: Item): string | null {
  const status = statusOf(item);
  const starred = props.starredIds.has(item.uid);
  if (status === "preparing") return "preparing";
  if (status === "cv") return "cv";
  if (status === "interview" || status === "reply") return "interview";
  if (status === "offer") return "offer";
  if (status === "no") return "no";
  if (starred) return "interested";
  return null;
}

const columns = computed(() =>
  COLUMNS.map((column) => ({
    ...column,
    items: allItems.value.filter((item) => columnOf(item) === column.id),
  })),
);

function noteCount(uid: string): number {
  return notes.value.filter((note) => note.uid === uid).length;
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    statusItems.value = await getItems("all", "", { statusOnly: true, limit: 500 });
    if (!STATIC_MODE) {
      const data = await getNotes().catch(() => ({ ok: true, items: [] }));
      notes.value = data.items || [];
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Kanban yüklənmədi";
    statusItems.value = [];
  } finally {
    loading.value = false;
  }
}

function changeStatus(item: Item, status: string, label: string) {
  const previous = statusOf(item);
  emit("set-status", item, status);
  showToast(`"${item.title}" → ${label}`, {
    type: "success",
    action: {
      label: "Geri qaytar",
      run: () => emit("set-status", item, previous),
    },
  });
}

function onDragStart(uid: string, event: DragEvent) {
  draggedUid.value = uid;
  event.dataTransfer?.setData("text/plain", uid);
  if (event.dataTransfer) event.dataTransfer.effectAllowed = "move";
}

function onDrop(columnId: string) {
  const uid = draggedUid.value;
  draggedUid.value = "";
  if (!uid) return;
  const item = allItems.value.find((entry) => entry.uid === uid);
  const column = COLUMNS.find((entry) => entry.id === columnId);
  if (!item || !column) return;
  if (columnOf(item) === column.id) return;
  if (columnId === "interested" && !props.starredIds.has(item.uid)) {
    emit("toggle-star", item);
    return;
  }
  changeStatus(item, column.status, column.title);
}

function onSelectStatus(item: Item, event: Event) {
  const value = (event.target as HTMLSelectElement).value;
  const label = STATUS_OPTIONS.find((option) => option.value === value)?.label || value;
  changeStatus(item, value, label);
}

onMounted(load);
watch(() => props.dataVersion, load);
</script>

<template>
  <section class="kanban-view">
    <div class="section-head">
      <div>
        <span class="eyebrow">MÜRACİƏT İDARƏETMƏSİ</span>
        <h2>Kanban</h2>
      </div>
      <div class="section-head-right">
        <span class="count-pill">{{ allItems.length }} elan</span>
        <BaseButton size="sm" icon="refresh" @click="load">Yenilə</BaseButton>
      </div>
    </div>

    <p v-if="loading" class="state">Yüklənir…</p>
    <div v-else-if="error" class="state error">
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <div v-else-if="!allItems.length" class="state empty-state">
      <AppIcon name="kanban" :size="26" />
      <p>Kanban üçün hələ ulduzlanmış və ya status verilmiş elan yoxdur.</p>
    </div>

    <div v-else class="kanban-board" role="list">
      <div
        v-for="column in columns"
        :key="column.id"
        class="kanban-col"
        role="listitem"
        :aria-label="column.title"
        @dragover.prevent
        @drop="onDrop(column.id)"
      >
        <div class="kanban-col-head">
          <span class="kanban-col-title">{{ column.title }}</span>
          <span class="kanban-count">{{ column.items.length }}</span>
        </div>
        <div class="kanban-cards">
          <article
            v-for="item in column.items"
            :key="item.uid"
            class="kanban-card"
            draggable="true"
            @dragstart="onDragStart(item.uid, $event)"
          >
            <div class="kanban-card-top">
              <span class="kind">{{ item.kind.replace("_", " ") }}</span>
              <span
                v-if="item.deadline && itemDeadlineInfo(item.deadline).label"
                class="dl-chip"
                :class="`dl-${itemDeadlineInfo(item.deadline).tone}`"
              >
                {{ itemDeadlineInfo(item.deadline).label }}
              </span>
            </div>
            <a
              class="kanban-card-title"
              :href="safeUrl(item.url)"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ item.title }}
            </a>
            <small class="kanban-company">{{ item.company || item.source }}</small>
            <div class="kanban-meta">
              <button
                type="button"
                class="star kanban-star"
                :class="{ on: starredIds.has(item.uid) }"
                :aria-label="starredIds.has(item.uid) ? 'Ulduzdan çıxar' : 'Ulduzla'"
                @click="emit('toggle-star', item)"
              >
                {{ starredIds.has(item.uid) ? "★" : "☆" }}
              </button>
              <span v-if="noteCount(item.uid)" class="kanban-note"
                ><AppIcon name="note" :size="12" /> {{ noteCount(item.uid) }}</span
              >
            </div>
            <select
              class="kanban-select"
              :value="column.status"
              :aria-label="item.title + ' statusu'"
              @change="onSelectStatus(item, $event)"
            >
              <option v-for="option in STATUS_OPTIONS" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </article>
          <p v-if="!column.items.length" class="kanban-empty">Boş</p>
        </div>
      </div>
    </div>
  </section>
</template>
