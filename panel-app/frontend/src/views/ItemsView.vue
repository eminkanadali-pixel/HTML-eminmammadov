<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import ItemCard from "@/components/ItemCard.vue";
import SkeletonCards from "@/components/SkeletonCards.vue";
import AppIcon from "@/components/AppIcon.vue";
import { STATIC_MODE } from "@/api/static";
import {
  deleteSavedSearch,
  getSavedSearches,
  saveSavedSearch,
  type SavedSearch,
} from "@/api/client";
import { getItems, getStatusHistory, type StatusHistory } from "@/api/client";
import { safeUrl } from "@/lib/url";
import type { Item } from "@/types";

const props = defineProps<{
  kind: string;
  title: string;
  q: string;
  starredIds: Set<string>;
  statuses: Record<string, string>;
  readIds: Set<string>;
  statusOnly?: boolean;
}>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
  (e: "mark-all-read", items: Item[]): void;
}>();

const items = ref<Item[]>([]);
const loading = ref(false);
const loadingMore = ref(false);
const error = ref("");
const hours = ref(0);
const onlyNew = ref(false);
const onlyUnread = ref(false);
const sort = ref("new");
const offset = ref(0);
const hasMore = ref(false);
const history = ref<StatusHistory[]>([]);
const pageSize = 100;
const isStatic = STATIC_MODE;
const savedSearches = ref<SavedSearch[]>([]);
const selectedPreset = ref<number | "">("");
const presetName = ref("");
const presetBusy = ref(false);
const presetMessage = ref("");
let presetTimer: ReturnType<typeof setTimeout> | null = null;

async function load(reset = true) {
  loading.value = true;
  error.value = "";
  if (reset) {
    offset.value = 0;
    items.value = [];
  }
  try {
    const rows = await getItems(props.kind, props.q, {
      hours: hours.value,
      onlyNew: onlyNew.value,
      statusOnly: props.statusOnly,
      limit: pageSize,
      offset: offset.value,
    });
    items.value = reset ? rows : items.value.concat(rows);
    hasMore.value = rows.length === pageSize;
    offset.value += rows.length;
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "API xətası";
    items.value = [];
    hasMore.value = false;
  } finally {
    loading.value = false;
    loadingMore.value = false;
  }
}

async function loadHistory() {
  if (!props.statusOnly) return;
  try {
    history.value = await getStatusHistory();
  } catch {
    history.value = [];
  }
}

function loadMore() {
  if (!hasMore.value || loadingMore.value) return;
  loadingMore.value = true;
  load(false);
}

const sorted = computed(() => {
  const arr = [...items.value];
  if (sort.value === "score") {
    arr.sort((a, b) => (b.score || 0) - (a.score || 0));
  }
  // "new" rejimində serverdən gələn sıra saxlanılır (müxtəlif şirkətlər növbələşir)
  return arr;
});
const visible = computed(() =>
  onlyUnread.value ? sorted.value.filter((it) => !props.readIds.has(it.uid)) : sorted.value,
);

function statusOf(item: Item): string {
  return props.statuses[item.uid] || item.status || "";
}

function printPage() {
  window.print();
}

function markAllVisible() {
  emit("mark-all-read", visible.value);
}

function exportCsv() {
  const head = ["başlıq", "kateqoriya", "şirkət", "mənbə", "tarix", "bal", "status", "link"];
  const rows = visible.value.map((it) => [
    it.title,
    it.kind,
    it.company || "",
    it.source || "",
    it.published || "",
    it.score || 0,
    statusOf(it),
    it.url || "",
  ]);
  const csv = [head, ...rows]
    .map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(","))
    .join("\r\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `panel-${props.kind}.csv`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function flashPreset(text: string) {
  presetMessage.value = text;
  if (presetTimer) clearTimeout(presetTimer);
  presetTimer = setTimeout(() => {
    presetMessage.value = "";
  }, 3500);
}

async function loadPresets() {
  if (isStatic) return;
  try {
    const data = await getSavedSearches();
    savedSearches.value = data.items || [];
  } catch {
    savedSearches.value = [];
  }
}

function currentParams(): Record<string, unknown> {
  return {
    hours: hours.value,
    sort: sort.value,
    onlyNew: onlyNew.value,
    onlyUnread: onlyUnread.value,
  };
}

async function savePreset() {
  const name = presetName.value.trim();
  if (!name || presetBusy.value) return;
  presetBusy.value = true;
  try {
    await saveSavedSearch(name, currentParams());
    presetName.value = "";
    await loadPresets();
    flashPreset("Axtarış preset kimi saxlanıldı.");
  } catch (cause) {
    flashPreset(cause instanceof Error ? cause.message : "Preset saxlanmadı");
  } finally {
    presetBusy.value = false;
  }
}

function applyPreset() {
  const id = Number(selectedPreset.value);
  const preset = savedSearches.value.find((item) => item.id === id);
  if (!preset) return;
  const params = preset.params || {};
  hours.value = Number(params.hours ?? 0);
  sort.value = params.sort === "score" ? "score" : "new";
  onlyNew.value = Boolean(params.onlyNew);
  onlyUnread.value = Boolean(params.onlyUnread);
  void load(true);
  flashPreset(`Preset tətbiq olundu: ${preset.name}`);
}

async function removePreset() {
  const id = Number(selectedPreset.value);
  if (!id) return;
  try {
    await deleteSavedSearch(id);
    selectedPreset.value = "";
    await loadPresets();
    flashPreset("Preset silindi.");
  } catch (cause) {
    flashPreset(cause instanceof Error ? cause.message : "Preset silinmədi");
  }
}

onMounted(() => {
  load(true);
  loadHistory();
  void loadPresets();
});

let searchTimer: ReturnType<typeof setTimeout> | null = null;
watch(
  () => props.q,
  () => {
    if (searchTimer) clearTimeout(searchTimer);
    searchTimer = setTimeout(() => load(true), 250);
  },
);
watch(
  () => [props.kind, hours.value, onlyNew.value],
  () => load(true),
);

onUnmounted(() => {
  if (searchTimer) clearTimeout(searchTimer);
  if (presetTimer) clearTimeout(presetTimer);
});
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">{{ statusOnly ? "MÜRACİƏTLƏR" : "BÖLMƏ" }}</span>
        <h2>{{ title }}</h2>
      </div>
      <span class="count-pill">{{ visible.length }} nəticə</span>
    </div>

    <div class="filters">
      <select v-model.number="hours">
        <option :value="0">Bütün vaxtlar</option>
        <option :value="1">Son 1 saat</option>
        <option :value="6">Son 6 saat</option>
        <option :value="24">Son 24 saat</option>
        <option :value="168">Son 7 gün</option>
      </select>
      <select v-model="sort">
        <option value="new">Ən yeni</option>
        <option value="score">Uyğunluq balı</option>
      </select>
      <label class="check"> <input v-model="onlyNew" type="checkbox" /> yalnız YENİ </label>
      <label class="check"> <input v-model="onlyUnread" type="checkbox" /> oxunmamış </label>
      <button class="secondary" @click="markAllVisible">
        <AppIcon name="check" :size="14" /> Hamısını oxu
      </button>
      <button class="secondary" @click="exportCsv">
        <AppIcon name="download" :size="14" /> CSV
      </button>
      <button class="secondary" @click="printPage"><AppIcon name="print" :size="14" /> Çap</button>
      <template v-if="!isStatic">
        <select
          v-if="savedSearches.length"
          v-model="selectedPreset"
          class="preset-select"
          aria-label="Saxlanmış axtarışlar"
          @change="applyPreset"
        >
          <option value="">Saxlanmış axtarışlar…</option>
          <option v-for="preset in savedSearches" :key="preset.id" :value="preset.id">
            {{ preset.name }}
          </option>
        </select>
        <button v-if="selectedPreset" class="secondary" @click="removePreset">Preseti sil</button>
        <span class="preset-save">
          <input
            v-model="presetName"
            class="preset-input"
            maxlength="80"
            placeholder="Preset adı…"
            @keyup.enter="savePreset"
          />
          <button
            class="secondary"
            :disabled="presetBusy || !presetName.trim()"
            @click="savePreset"
          >
            Saxla
          </button>
        </span>
      </template>
    </div>
    <p v-if="presetMessage" class="banner info preset-banner" role="status">{{ presetMessage }}</p>

    <SkeletonCards v-if="loading" :count="6" />
    <p v-else-if="error" class="state error">{{ error }}</p>
    <p v-else-if="!visible.length" class="state">
      {{ statusOnly ? "Müraciət statusu olan elan yoxdur." : "Bu bölmədə hələ məlumat yoxdur." }}
    </p>
    <div v-else class="cards">
      <ItemCard
        v-for="item in visible"
        :key="item.uid"
        :item="item"
        :starred="starredIds.has(item.uid)"
        :status="statusOf(item)"
        :read="readIds.has(item.uid)"
        @toggle-star="emit('toggle-star', $event)"
        @cycle-status="emit('cycle-status', $event)"
        @mark-read="emit('mark-read', $event)"
      />
    </div>

    <div v-if="hasMore" class="more-wrap">
      <button class="more" :disabled="loadingMore" @click="loadMore">
        {{ loadingMore ? "Yüklənir…" : "Daha çox yüklə ↓" }}
      </button>
    </div>

    <div v-if="statusOnly && history.length" class="panel history">
      <h3>Status tarixçəsi</h3>
      <div v-for="h in history" :key="h.id" class="history-row">
        <span class="chip">{{ h.value || "status silindi" }}</span>
        <a :href="safeUrl(h.url)" target="_blank" rel="noopener noreferrer">{{
          h.title || h.uid
        }}</a>
        <small>{{ h.ts }}</small>
      </div>
    </div>
  </section>
</template>
