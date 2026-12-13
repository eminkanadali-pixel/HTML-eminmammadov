<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import ItemCard from "@/components/ItemCard.vue";
import { getItems } from "@/api/client";
import type { Item } from "@/types";

const props = defineProps<{
  kind: string;
  title: string;
  q: string;
  starredIds: Set<string>;
  statuses: Record<string, string>;
  statusOnly?: boolean;
}>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
}>();

const items = ref<Item[]>([]);
const loading = ref(false);
const error = ref("");
const hours = ref(0);
const onlyNew = ref(false);
const sort = ref("new");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    items.value = await getItems(props.kind, props.q, {
      hours: hours.value,
      onlyNew: onlyNew.value,
      statusOnly: props.statusOnly,
      limit: props.statusOnly ? 500 : 200,
    });
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "API xətası";
    items.value = [];
  } finally {
    loading.value = false;
  }
}

const sorted = computed(() => {
  const arr = [...items.value];
  if (sort.value === "score") {
    arr.sort((a, b) => (b.score || 0) - (a.score || 0));
  } else {
    arr.sort((a, b) => (b.published_ts || 0) - (a.published_ts || 0));
  }
  return arr;
});

function statusOf(item: Item): string {
  return props.statuses[item.uid] || item.status || "";
}

function printPage() {
  window.print();
}

function exportCsv() {
  const head = ["başlıq", "kateqoriya", "şirkət", "mənbə", "tarix", "bal", "status", "link"];
  const rows = sorted.value.map((it) => [
    it.title, it.kind, it.company || "", it.source || "",
    it.published || "", it.score || 0, statusOf(it), it.url || "",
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

onMounted(load);
watch(() => [props.kind, props.q, hours.value, onlyNew.value], load);
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">{{ statusOnly ? "MÜRACİƏTLƏR" : "BÖLMƏ" }}</span>
        <h2>{{ title }}</h2>
      </div>
      <span class="count-pill">{{ sorted.length }} nəticə</span>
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
      <label class="check">
        <input v-model="onlyNew" type="checkbox" /> yalnız YENİ
      </label>
      <button class="secondary" @click="exportCsv">⬇ CSV</button>
      <button class="secondary" @click="printPage">🖨 Çap</button>
    </div>

    <p v-if="loading" class="state">Yüklənir…</p>
    <p v-else-if="error" class="state error">{{ error }}</p>
    <p v-else-if="!sorted.length" class="state">
      {{ statusOnly ? "Müraciət statusu olan elan yoxdur." : "Bu bölmədə hələ məlumat yoxdur." }}
    </p>
    <div v-else class="cards">
      <ItemCard
        v-for="item in sorted"
        :key="item.uid"
        :item="item"
        :starred="starredIds.has(item.uid)"
        :status="statusOf(item)"
        @toggle-star="emit('toggle-star', $event)"
        @cycle-status="emit('cycle-status', $event)"
      />
    </div>
  </section>
</template>
