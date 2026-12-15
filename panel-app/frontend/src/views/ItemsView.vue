<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import ItemCard from "@/components/ItemCard.vue";
import ItemDrawer from "@/components/ItemDrawer.vue";
import SkeletonCards from "@/components/SkeletonCards.vue";
import VirtualList from "@/components/VirtualList.vue";
import AppIcon from "@/components/AppIcon.vue";
import HighlightText from "@/components/HighlightText.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { STATIC_MODE } from "@/api/static";
import {
  deleteSavedSearch,
  getItems,
  getSavedSearches,
  getStatusHistory,
  saveSavedSearch,
  type SavedSearch,
  type StatusHistory,
} from "@/api/client";
import { itemDeadlineInfo } from "@/lib/dates";
import { readHashQuery, writeHashQuery } from "@/lib/urlState";
import { safeUrl } from "@/lib/url";
import { useSettings, type ItemsViewMode } from "@/composables/useSettings";
import { askConfirm } from "@/composables/useConfirm";
import type { Item } from "@/types";

const props = defineProps<{
  kind: string;
  title: string;
  q: string;
  starredIds: Set<string>;
  statuses: Record<string, string>;
  readIds: Set<string>;
  archivedIds?: Set<string>;
  dataVersion?: number;
  statusOnly?: boolean;
}>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
  (e: "mark-all-read", items: Item[]): void;
  (e: "set-status", item: Item, value: string): void;
  (e: "archive", items: Item[]): void;
  (
    e: "bulk-action",
    payload: { action: "star" | "read" | "archive" | "status"; items: Item[]; status?: string },
  ): void;
  (e: "search", value: string): void;
}>();

const settings = useSettings();
const isStatic = STATIC_MODE;
const archivedIds = computed(() => props.archivedIds || new Set<string>());

const initial = readHashQuery();
const validViews: ItemsViewMode[] = ["cards", "table", "compact"];
const urlView = initial.get("view") as ItemsViewMode | null;
const viewMode = ref<ItemsViewMode>(
  urlView && validViews.includes(urlView) ? urlView : settings.itemsView.value || "cards",
);

const STATUS_LABELS: Record<string, string> = {
  preparing: "Hazırlanır",
  cv: "Göndərilib",
  reply: "Cavab gəldi",
  interview: "Müsahibə",
  offer: "Təklif",
  no: "Rədd",
};

const items = ref<Item[]>([]);
const loading = ref(false);
const loadingMore = ref(false);
const error = ref("");
const hours = ref(Number(initial.get("hours") || 0) || 0);
const onlyNew = ref(initial.get("new") === "1");
const onlyUnread = ref(initial.get("unread") === "1");
const sort = ref(initial.get("sort") === "score" ? "score" : "new");
const companyFilter = ref(initial.get("company") || "");
const cityFilter = ref(initial.get("city") || "");
const sourceFilter = ref(initial.get("source") || "");
const statusFilter = ref(initial.get("status") || "");
const deadlineFilter = ref(initial.get("deadline") || "");
const page = ref(Math.max(1, Number(initial.get("page") || 1) || 1));
const selectedItemUid = ref(initial.get("item") || "");
const drawerItem = ref<Item | null>(null);
const selectedIds = ref<Set<string>>(new Set());
const focusedIndex = ref(-1);
const bulkStatus = ref("cv");
const hasMore = ref(false);
const history = ref<StatusHistory[]>([]);
const pageSize = 100;

const savedSearches = ref<SavedSearch[]>([]);
const selectedPreset = ref<number | "">("");
const presetName = ref("");
const presetBusy = ref(false);
const presetMessage = ref("");
let presetTimer: ReturnType<typeof setTimeout> | null = null;
let applyingUrl = false;
let searchTimer: ReturnType<typeof setTimeout> | null = null;

const viewOptions: { value: ItemsViewMode; label: string; icon: string }[] = [
  { value: "cards", label: "Kart", icon: "grid" },
  { value: "table", label: "Cədvəl", icon: "rows" },
  { value: "compact", label: "Sıx", icon: "layers" },
];

function statusOf(item: Item): string {
  return props.statuses[item.uid] || item.status || "";
}

function matchesDeadline(item: Item, value: string): boolean {
  if (!value) return true;
  const info = itemDeadlineInfo(item.deadline);
  if (value === "none") return info.days === null;
  if (value === "expired") return info.tone === "expired";
  if (info.days === null) return false;
  return info.days >= 0 && info.days <= Number(value);
}

const filtered = computed(() => {
  let list = [...items.value];
  if (archivedIds.value.size) list = list.filter((item) => !archivedIds.value.has(item.uid));
  if (onlyUnread.value) list = list.filter((item) => !props.readIds.has(item.uid));
  if (companyFilter.value) {
    const needle = companyFilter.value.toLowerCase();
    list = list.filter((item) => (item.company || "").toLowerCase() === needle);
  }
  if (cityFilter.value) {
    const needle = cityFilter.value.toLowerCase();
    list = list.filter((item) => (item.location || "").toLowerCase().includes(needle));
  }
  if (sourceFilter.value) list = list.filter((item) => (item.source || "") === sourceFilter.value);
  if (statusFilter.value === "__none__") list = list.filter((item) => !statusOf(item));
  else if (statusFilter.value) list = list.filter((item) => statusOf(item) === statusFilter.value);
  if (deadlineFilter.value)
    list = list.filter((item) => matchesDeadline(item, deadlineFilter.value));
  if (sort.value === "score") list.sort((a, b) => (b.score || 0) - (a.score || 0));
  return list;
});

const visible = computed(() => filtered.value);

const companyOptions = computed(() =>
  [...new Set(items.value.map((item) => item.company || "").filter(Boolean))].sort((a, b) =>
    a.localeCompare(b),
  ),
);
const cityOptions = computed(() =>
  [...new Set(items.value.map((item) => item.location || "").filter(Boolean))].sort((a, b) =>
    a.localeCompare(b),
  ),
);
const sourceOptions = computed(() =>
  [...new Set(items.value.map((item) => item.source || "").filter(Boolean))].sort((a, b) =>
    a.localeCompare(b),
  ),
);
const statusOptions = computed(() => {
  const present = new Set<string>();
  for (const item of items.value) {
    const value = statusOf(item);
    if (value) present.add(value);
  }
  if (statusFilter.value) present.add(statusFilter.value);
  return [...present].sort().map((value) => ({ value, label: STATUS_LABELS[value] || value }));
});

type ChipDef = { key: string; label: string; clear: () => void };
const activeChips = computed<ChipDef[]>(() => {
  const chips: ChipDef[] = [];
  if (props.q.trim()) {
    chips.push({
      key: "q",
      label: `Axtarış: ${props.q.trim()}`,
      clear: () => emit("search", ""),
    });
  }
  if (hours.value) {
    const labels: Record<number, string> = {
      1: "Son 1 saat",
      6: "Son 6 saat",
      24: "Son 24 saat",
      168: "Son 7 gün",
    };
    chips.push({
      key: "hours",
      label: labels[hours.value] || `${hours.value} saat`,
      clear: () => (hours.value = 0),
    });
  }
  if (onlyNew.value)
    chips.push({ key: "new", label: "Yalnız YENİ", clear: () => (onlyNew.value = false) });
  if (onlyUnread.value)
    chips.push({ key: "unread", label: "Oxunmamış", clear: () => (onlyUnread.value = false) });
  if (companyFilter.value)
    chips.push({
      key: "company",
      label: `Şirkət: ${companyFilter.value}`,
      clear: () => (companyFilter.value = ""),
    });
  if (cityFilter.value)
    chips.push({
      key: "city",
      label: `Şəhər: ${cityFilter.value}`,
      clear: () => (cityFilter.value = ""),
    });
  if (sourceFilter.value)
    chips.push({
      key: "source",
      label: `Mənbə: ${sourceFilter.value}`,
      clear: () => (sourceFilter.value = ""),
    });
  if (statusFilter.value)
    chips.push({
      key: "status",
      label:
        statusFilter.value === "__none__"
          ? "Status: yoxdur"
          : `Status: ${STATUS_LABELS[statusFilter.value] || statusFilter.value}`,
      clear: () => (statusFilter.value = ""),
    });
  if (deadlineFilter.value) {
    const labels: Record<string, string> = {
      "7": "Son tarix: 7 gün",
      "30": "Son tarix: 30 gün",
      expired: "Son tarix: bitib",
      none: "Son tarix: yoxdur",
    };
    chips.push({
      key: "deadline",
      label: labels[deadlineFilter.value] || "Son tarix",
      clear: () => (deadlineFilter.value = ""),
    });
  }
  return chips;
});

function hasActiveFilters(): boolean {
  return Boolean(
    props.q.trim() ||
    hours.value ||
    onlyNew.value ||
    onlyUnread.value ||
    companyFilter.value ||
    cityFilter.value ||
    sourceFilter.value ||
    statusFilter.value ||
    deadlineFilter.value,
  );
}

function resetFilters() {
  hours.value = 0;
  onlyNew.value = false;
  onlyUnread.value = false;
  companyFilter.value = "";
  cityFilter.value = "";
  sourceFilter.value = "";
  statusFilter.value = "";
  deadlineFilter.value = "";
  if (props.q.trim()) emit("search", "");
}

function syncUrl() {
  if (applyingUrl) return;
  writeHashQuery(
    {
      hours: hours.value || undefined,
      sort: sort.value === "score" ? "score" : undefined,
      new: onlyNew.value ? "1" : undefined,
      unread: onlyUnread.value ? "1" : undefined,
      view: viewMode.value !== "cards" ? viewMode.value : undefined,
      company: companyFilter.value || undefined,
      city: cityFilter.value || undefined,
      source: sourceFilter.value || undefined,
      status: statusFilter.value || undefined,
      deadline: deadlineFilter.value || undefined,
      page: page.value > 1 ? page.value : undefined,
      item: selectedItemUid.value || undefined,
    },
    true,
  );
}

async function load(reset = true) {
  loading.value = true;
  error.value = "";
  const requestLimit = reset ? Math.min(500, Math.max(pageSize, page.value * pageSize)) : pageSize;
  const requestOffset = reset ? 0 : items.value.length;
  try {
    const rows = await getItems(props.kind, props.q, {
      hours: hours.value,
      onlyNew: onlyNew.value,
      statusOnly: props.statusOnly,
      limit: requestLimit,
      offset: requestOffset,
    });
    items.value = reset ? rows : items.value.concat(rows);
    hasMore.value = rows.length === requestLimit || (!reset && rows.length === pageSize);
    if (reset) {
      page.value = Math.max(1, Math.ceil(items.value.length / pageSize));
      if (selectedItemUid.value) {
        const found = items.value.find((item) => item.uid === selectedItemUid.value);
        if (found) drawerItem.value = found;
      }
    }
    void nextTick(() => syncUrl());
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "API xətası";
    if (reset) items.value = [];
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
  void load(false);
}

function openItem(item: Item) {
  drawerItem.value = item;
  selectedItemUid.value = item.uid;
  syncUrl();
}

function closeDrawer() {
  drawerItem.value = null;
  selectedItemUid.value = "";
  syncUrl();
}

function archiveFromDrawer(item: Item) {
  emit("archive", [item]);
  closeDrawer();
}

function setView(mode: ItemsViewMode) {
  viewMode.value = mode;
  settings.setItemsView(mode);
  syncUrl();
}

function printPage() {
  window.print();
}

function markAllVisible() {
  emit("mark-all-read", visible.value);
  void loadHistory();
}

function exportCsv() {
  const head = [
    "başlıq",
    "kateqoriya",
    "şirkət",
    "mənbə",
    "tarix",
    "son_tarix",
    "bal",
    "status",
    "link",
  ];
  const rows = visible.value.map((it) => [
    it.title,
    it.kind,
    it.company || "",
    it.source || "",
    it.published || "",
    it.deadline || "",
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
    view: viewMode.value,
    company: companyFilter.value,
    city: cityFilter.value,
    source: sourceFilter.value,
    status: statusFilter.value,
    deadline: deadlineFilter.value,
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
    flashPreset("Görünüş preset kimi saxlanıldı.");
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
  const str = (key: string) => (typeof params[key] === "string" ? (params[key] as string) : "");
  hours.value = Number(params.hours ?? 0) || 0;
  sort.value = params.sort === "score" ? "score" : "new";
  onlyNew.value = Boolean(params.onlyNew);
  onlyUnread.value = Boolean(params.onlyUnread);
  const presetView = str("view") as ItemsViewMode;
  if (validViews.includes(presetView)) viewMode.value = presetView;
  companyFilter.value = str("company");
  cityFilter.value = str("city");
  sourceFilter.value = str("source");
  statusFilter.value = str("status");
  deadlineFilter.value = str("deadline");
  void load(true);
  flashPreset(`Preset tətbiq olundu: ${preset.name}`);
}

async function removePreset() {
  const id = Number(selectedPreset.value);
  if (!id) return;
  const confirmed = await askConfirm({
    title: "Preseti silmək istəyirsiniz?",
    message: "Bu görünüş preset-i silinəcək.",
    confirmLabel: "Sil",
    danger: true,
  });
  if (!confirmed) return;
  try {
    await deleteSavedSearch(id);
    selectedPreset.value = "";
    await loadPresets();
    flashPreset("Preset silindi.");
  } catch (cause) {
    flashPreset(cause instanceof Error ? cause.message : "Preset silinmədi");
  }
}

const allVisibleSelected = computed(
  () => visible.value.length > 0 && visible.value.every((item) => selectedIds.value.has(item.uid)),
);
const selectedItems = computed(() => items.value.filter((item) => selectedIds.value.has(item.uid)));

function toggleSelect(item: Item) {
  const next = new Set(selectedIds.value);
  if (next.has(item.uid)) next.delete(item.uid);
  else next.add(item.uid);
  selectedIds.value = next;
}

function toggleSelectAll() {
  if (allVisibleSelected.value) {
    selectedIds.value = new Set();
    return;
  }
  selectedIds.value = new Set(visible.value.map((item) => item.uid));
}

function clearSelection() {
  selectedIds.value = new Set();
}

function bulkAction(action: "star" | "read" | "archive" | "status", status?: string) {
  const list = selectedItems.value;
  if (!list.length) return;
  emit("bulk-action", { action, items: list, status });
  selectedIds.value = new Set();
}

const focusedItem = computed<Item | null>(() => {
  const idx = focusedIndex.value;
  return idx >= 0 && idx < visible.value.length ? visible.value[idx] : null;
});

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null;
  if (!el) return false;
  const tag = el.tagName?.toLowerCase() || "";
  return ["input", "textarea", "select"].includes(tag) || Boolean(el.isContentEditable);
}

function onKeydown(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  if (isTypingTarget(event.target)) return;
  if (document.querySelector(".modal-backdrop, .drawer-backdrop, .palette-backdrop")) return;
  const key = event.key.toLowerCase();
  const list = visible.value;
  if (!list.length) return;
  if (key === "j") {
    event.preventDefault();
    focusedIndex.value = Math.min(focusedIndex.value + 1, list.length - 1);
    scrollFocusedIntoView();
    return;
  }
  if (key === "k") {
    event.preventDefault();
    focusedIndex.value = Math.max(focusedIndex.value - 1, 0);
    scrollFocusedIntoView();
    return;
  }
  const item = focusedItem.value;
  if (!item) return;
  if (key === "s") {
    event.preventDefault();
    emit("toggle-star", item);
  } else if (key === "r") {
    event.preventDefault();
    emit("mark-read", item);
  } else if (key === "e") {
    event.preventDefault();
    emit("archive", [item]);
  } else if (key === "enter") {
    event.preventDefault();
    openItem(item);
  }
}

function scrollFocusedIntoView() {
  const item = focusedItem.value;
  if (!item) return;
  void nextTick(() => {
    document
      .querySelector(`[data-uid="${CSS.escape(item.uid)}"]`)
      ?.scrollIntoView({ block: "nearest" });
  });
}

function applyParamsFromUrl() {
  const params = readHashQuery();
  hours.value = Number(params.get("hours") || 0) || 0;
  sort.value = params.get("sort") === "score" ? "score" : "new";
  onlyNew.value = params.get("new") === "1";
  onlyUnread.value = params.get("unread") === "1";
  const view = params.get("view") as ItemsViewMode | null;
  viewMode.value = view && validViews.includes(view) ? view : "cards";
  companyFilter.value = params.get("company") || "";
  cityFilter.value = params.get("city") || "";
  sourceFilter.value = params.get("source") || "";
  statusFilter.value = params.get("status") || "";
  deadlineFilter.value = params.get("deadline") || "";
  page.value = Math.max(1, Number(params.get("page") || 1) || 1);
  selectedItemUid.value = params.get("item") || "";
}

function onUrlChange() {
  if (
    window.location.hash.split("?")[0] !==
    `#/${props.kind === "all" && props.statusOnly ? "applied" : props.kind}`
  ) {
    return;
  }
  applyingUrl = true;
  applyParamsFromUrl();
  void load(true);
  void nextTick(() => {
    applyingUrl = false;
  });
}

onMounted(() => {
  void load(true);
  void loadHistory();
  void loadPresets();
  document.addEventListener("keydown", onKeydown);
  window.addEventListener("popstate", onUrlChange);
  window.addEventListener("hashchange", onUrlChange);
});

onUnmounted(() => {
  document.removeEventListener("keydown", onKeydown);
  window.removeEventListener("popstate", onUrlChange);
  window.removeEventListener("hashchange", onUrlChange);
  if (searchTimer) clearTimeout(searchTimer);
  if (presetTimer) clearTimeout(presetTimer);
});

watch(
  () => props.q,
  () => {
    if (searchTimer) clearTimeout(searchTimer);
    searchTimer = setTimeout(() => void load(true), 250);
  },
);
watch([hours, onlyNew], () => {
  if (!applyingUrl) void load(true);
});
watch(
  () => props.dataVersion,
  () => {
    void load(true);
  },
);
watch(
  [
    hours,
    sort,
    onlyNew,
    onlyUnread,
    viewMode,
    companyFilter,
    cityFilter,
    sourceFilter,
    statusFilter,
    deadlineFilter,
    page,
    selectedItemUid,
  ],
  () => {
    if (!applyingUrl) syncUrl();
  },
);
watch(visible, (list) => {
  if (focusedIndex.value >= list.length) focusedIndex.value = list.length - 1;
  if (selectedIds.value.size) {
    const allowed = new Set(items.value.map((item) => item.uid));
    const next = new Set([...selectedIds.value].filter((uid) => allowed.has(uid)));
    if (next.size !== selectedIds.value.size) selectedIds.value = next;
  }
});
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">{{ statusOnly ? "MÜRACİƏTLƏR" : "BÖLMƏ" }}</span>
        <h2>{{ title }}</h2>
      </div>
      <div class="section-head-right">
        <span class="count-pill">{{ visible.length }} nəticə</span>
        <div class="view-switch" role="group" aria-label="Görünüş rejimi">
          <button
            v-for="option in viewOptions"
            :key="option.value"
            type="button"
            class="view-btn"
            :class="{ on: viewMode === option.value }"
            :title="option.label + ' görünüşü'"
            :aria-pressed="viewMode === option.value"
            @click="setView(option.value)"
          >
            <AppIcon :name="option.icon" :size="15" />
            <span>{{ option.label }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="filters">
      <select v-model.number="hours" aria-label="Tarix aralığı">
        <option :value="0">Bütün vaxtlar</option>
        <option :value="1">Son 1 saat</option>
        <option :value="6">Son 6 saat</option>
        <option :value="24">Son 24 saat</option>
        <option :value="168">Son 7 gün</option>
      </select>
      <select v-model="sort" aria-label="Sıralama">
        <option value="new">Ən yeni</option>
        <option value="score">Uyğunluq balı</option>
      </select>
      <select v-if="companyOptions.length" v-model="companyFilter" aria-label="Şirkət">
        <option value="">Bütün şirkətlər</option>
        <option v-for="option in companyOptions" :key="option" :value="option">{{ option }}</option>
      </select>
      <select v-if="cityOptions.length" v-model="cityFilter" aria-label="Şəhər">
        <option value="">Bütün şəhərlər</option>
        <option v-for="option in cityOptions" :key="option" :value="option">{{ option }}</option>
      </select>
      <select v-if="sourceOptions.length" v-model="sourceFilter" aria-label="Mənbə">
        <option value="">Bütün mənbələr</option>
        <option v-for="option in sourceOptions" :key="option" :value="option">{{ option }}</option>
      </select>
      <select v-model="statusFilter" aria-label="Status">
        <option value="">Bütün statuslar</option>
        <option value="__none__">Status yoxdur</option>
        <option v-for="option in statusOptions" :key="option.value" :value="option.value">
          {{ option.label }}
        </option>
      </select>
      <select v-model="deadlineFilter" aria-label="Son tarix">
        <option value="">Son tarix: hamısı</option>
        <option value="7">7 gündə bitən</option>
        <option value="30">30 gündə bitən</option>
        <option value="expired">Bitmiş</option>
        <option value="none">Tarixsiz</option>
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
          <option value="">Saxlanmış görünüşlər…</option>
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

    <div v-if="activeChips.length" class="active-filters" aria-label="Aktiv filtrlər">
      <button
        v-for="chip in activeChips"
        :key="chip.key"
        type="button"
        class="ui-chip active"
        @click="chip.clear()"
      >
        {{ chip.label }} <span class="ui-chip-x">×</span>
      </button>
      <button type="button" class="secondary chip-reset" @click="resetFilters">
        Hamısını təmizlə
      </button>
    </div>
    <p v-if="presetMessage" class="banner info preset-banner" role="status">{{ presetMessage }}</p>

    <div v-if="selectedIds.size" class="bulk-bar" role="region" aria-label="Toplu əməliyyatlar">
      <span class="bulk-count">{{ selectedIds.size }} seçildi</span>
      <BaseButton size="sm" icon="star" @click="bulkAction('star')">Ulduzla</BaseButton>
      <BaseButton size="sm" icon="check" @click="bulkAction('read')">Oxunmuş</BaseButton>
      <label class="bulk-status">
        <span class="sr-only">Status seç</span>
        <select v-model="bulkStatus" aria-label="Toplu status">
          <option value="">Statusu sil</option>
          <option value="preparing">Hazırlanır</option>
          <option value="cv">Göndərilib</option>
          <option value="interview">Müsahibə</option>
          <option value="offer">Təklif</option>
          <option value="no">Rədd</option>
        </select>
      </label>
      <BaseButton size="sm" @click="bulkAction('status', bulkStatus)">Statusu tətbiq et</BaseButton>
      <BaseButton size="sm" icon="archive" @click="bulkAction('archive')">Arxivlə</BaseButton>
      <BaseButton variant="ghost" size="sm" @click="clearSelection">Seçimi ləğv et</BaseButton>
    </div>

    <SkeletonCards v-if="loading" :count="6" />
    <div v-else-if="error" class="state error">
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load(true)">Yenidən cəhd et</BaseButton>
    </div>
    <div v-else-if="!visible.length" class="state empty-state">
      <AppIcon name="layers" :size="26" />
      <p>
        {{ statusOnly ? "Müraciət statusu olan elan yoxdur." : "Bu bölmədə uyğun məlumat yoxdur." }}
      </p>
      <BaseButton v-if="hasActiveFilters()" size="sm" @click="resetFilters">
        Filtrləri sıfırla
      </BaseButton>
    </div>

    <template v-else>
      <div v-if="viewMode === 'cards'" class="cards">
        <ItemCard
          v-for="(item, idx) in visible"
          :key="item.uid"
          :item="item"
          :starred="starredIds.has(item.uid)"
          :status="statusOf(item)"
          :read="readIds.has(item.uid)"
          :selectable="true"
          :selected="selectedIds.has(item.uid)"
          :focused="focusedItem?.uid === item.uid"
          :query="q"
          @toggle-star="emit('toggle-star', $event)"
          @cycle-status="emit('cycle-status', $event)"
          @mark-read="emit('mark-read', $event)"
          @open="openItem"
          @toggle-select="toggleSelect"
          @archive="emit('archive', [$event])"
          @click.self="focusedIndex = idx"
        />
      </div>

      <div v-else-if="viewMode === 'table'" class="table-view panel">
        <div class="table-head table-grid">
          <label class="select-box">
            <input
              type="checkbox"
              :checked="allVisibleSelected"
              aria-label="Hamısını seç"
              @change="toggleSelectAll"
            />
          </label>
          <span>Başlıq</span>
          <span>Şirkət</span>
          <span>Mənbə</span>
          <span>Tarix</span>
          <span>Son tarix</span>
          <span>Status</span>
          <span aria-hidden="true"></span>
        </div>
        <VirtualList
          :items="visible"
          :item-height="56"
          :max-height="660"
          aria-label="Elanlar cədvəli"
        >
          <template #default="{ item }">
            <div
              class="table-row table-grid"
              :class="{
                focused: focusedItem?.uid === item.uid,
                selected: selectedIds.has(item.uid),
              }"
              :data-uid="item.uid"
              @click="openItem(item)"
            >
              <label class="select-box" @click.stop>
                <input
                  type="checkbox"
                  :checked="selectedIds.has(item.uid)"
                  :aria-label="item.title + ' seç'"
                  @change="toggleSelect(item)"
                />
              </label>
              <span class="tr-title"><HighlightText :text="item.title" :query="q" /></span>
              <span>{{ item.company || "—" }}</span>
              <span>{{ item.source }}</span>
              <span>{{ item.published || "—" }}</span>
              <span>
                <span
                  v-if="item.deadline && itemDeadlineInfo(item.deadline).label"
                  class="dl-chip"
                  :class="`dl-${itemDeadlineInfo(item.deadline).tone}`"
                >
                  {{ itemDeadlineInfo(item.deadline).label }}
                </span>
                <template v-else>—</template>
              </span>
              <span>{{
                statusOf(item) ? STATUS_LABELS[statusOf(item)] || statusOf(item) : "—"
              }}</span>
              <span class="tr-actions">
                <button
                  class="star"
                  :class="{ on: starredIds.has(item.uid) }"
                  @click.stop="emit('toggle-star', item)"
                >
                  {{ starredIds.has(item.uid) ? "★" : "☆" }}
                </button>
              </span>
            </div>
          </template>
        </VirtualList>
      </div>

      <div v-else class="compact-view panel">
        <div class="compact-head">
          <label class="select-box">
            <input
              type="checkbox"
              :checked="allVisibleSelected"
              aria-label="Hamısını seç"
              @change="toggleSelectAll"
            />
          </label>
          <span>{{ visible.length }} elan</span>
        </div>
        <VirtualList :items="visible" :item-height="62" :max-height="680" aria-label="Sıx siyahı">
          <template #default="{ item }">
            <div
              class="compact-row"
              :class="{
                focused: focusedItem?.uid === item.uid,
                selected: selectedIds.has(item.uid),
              }"
              :data-uid="item.uid"
              @click="openItem(item)"
            >
              <label class="select-box" @click.stop>
                <input
                  type="checkbox"
                  :checked="selectedIds.has(item.uid)"
                  :aria-label="item.title + ' seç'"
                  @change="toggleSelect(item)"
                />
              </label>
              <div class="compact-main">
                <b><HighlightText :text="item.title" :query="q" /></b>
                <small>
                  {{ item.company || item.source }} · {{ item.location || "—" }}
                  <template v-if="item.published"> · {{ item.published }}</template>
                  <template v-if="item.salary"> · {{ item.salary }}</template>
                </small>
              </div>
              <span
                v-if="item.deadline && itemDeadlineInfo(item.deadline).label"
                class="dl-chip"
                :class="`dl-${itemDeadlineInfo(item.deadline).tone}`"
              >
                {{ itemDeadlineInfo(item.deadline).label }}
              </span>
              <button
                class="status-btn"
                :class="{ on: statusOf(item) }"
                @click.stop="emit('cycle-status', item)"
              >
                {{ STATUS_LABELS[statusOf(item)] || "Müraciət" }}
              </button>
              <button
                class="star"
                :class="{ on: starredIds.has(item.uid) }"
                @click.stop="emit('toggle-star', item)"
              >
                {{ starredIds.has(item.uid) ? "★" : "☆" }}
              </button>
            </div>
          </template>
        </VirtualList>
      </div>

      <div v-if="hasMore" class="more-wrap">
        <button class="more" :disabled="loadingMore" @click="loadMore">
          {{ loadingMore ? "Yüklənir…" : "Daha çox yüklə ↓" }}
        </button>
      </div>
    </template>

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

    <ItemDrawer
      :item="drawerItem"
      :starred="Boolean(drawerItem && starredIds.has(drawerItem.uid))"
      :status="drawerItem ? statusOf(drawerItem) : ''"
      :read="Boolean(drawerItem && readIds.has(drawerItem.uid))"
      @close="closeDrawer"
      @toggle-star="emit('toggle-star', $event)"
      @set-status="(item, value) => emit('set-status', item, value)"
      @mark-read="emit('mark-read', $event)"
      @archive="archiveFromDrawer"
    />
  </section>
</template>
