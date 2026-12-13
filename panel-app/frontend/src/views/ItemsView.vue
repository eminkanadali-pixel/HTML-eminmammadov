<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import ItemCard from "@/components/ItemCard.vue";
import { getItems } from "@/api/client";
import type { Item } from "@/types";

const props = defineProps<{
  kind: string;
  title: string;
  q: string;
  starredIds: Set<string>;
}>();
const emit = defineEmits<{ (e: "toggle-star", item: Item): void }>();

const items = ref<Item[]>([]);
const loading = ref(false);
const error = ref("");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    items.value = await getItems(props.kind, props.q);
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "API xətası";
    items.value = [];
  } finally {
    loading.value = false;
  }
}

onMounted(load);
watch(() => [props.kind, props.q], load);
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">BÖLMƏ</span>
        <h2>{{ title }}</h2>
      </div>
      <span class="count-pill">{{ items.length }} nəticə</span>
    </div>

    <p v-if="loading" class="state">Yüklənir…</p>
    <p v-else-if="error" class="state error">{{ error }}</p>
    <p v-else-if="!items.length" class="state">Bu bölmədə hələ məlumat yoxdur.</p>
    <div v-else class="cards">
      <ItemCard
        v-for="item in items"
        :key="item.uid"
        :item="item"
        :starred="starredIds.has(item.uid)"
        @toggle-star="emit('toggle-star', $event)"
      />
    </div>
  </section>
</template>
