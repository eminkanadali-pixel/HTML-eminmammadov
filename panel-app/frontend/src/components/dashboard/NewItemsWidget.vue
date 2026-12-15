<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { getItems } from "@/api/client";
import type { Item } from "@/types";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();

const loading = ref(true);
const error = ref("");
const items = ref<Item[]>([]);

async function load() {
  loading.value = items.value.length === 0;
  error.value = "";
  try {
    items.value = await getItems("all", "", { onlyNew: true, limit: 5 });
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Yeni elanlar yüklənmədi";
  } finally {
    loading.value = false;
  }
}

onMounted(load);
watch(
  () => props.dataVersion,
  () => void load(),
);
</script>

<template>
  <div class="widget-body">
    <div v-if="loading" class="ws-skel" aria-busy="true">
      <span class="sr-only">Yeni elanlar yüklənir…</span>
      <div v-for="n in 3" :key="n" class="ws-skel-row">
        <div class="sk sk-dot"></div>
        <div class="ws-skel-col">
          <div class="sk sk-line w80"></div>
          <div class="sk sk-line w50"></div>
        </div>
      </div>
    </div>
    <div v-else-if="error" class="widget-error" role="alert">
      <AppIcon name="cloud" :size="22" />
      <p>{{ error }}</p>
      <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
    </div>
    <div v-else-if="!items.length" class="widget-empty">
      <AppIcon name="newspaper" :size="24" />
      <b>Yeni elan yoxdur</b>
      <p>Növbəti yeniləmədə gələn yeni elanlar burada görünəcək.</p>
    </div>
    <ul v-else class="new-list">
      <li v-for="item in items" :key="item.uid">
        <a :href="safeUrl(item.url)" target="_blank" rel="noopener noreferrer">
          <AppIcon name="arrowUpRight" :size="13" />
          <span>
            <b>{{ item.title }}</b>
            <small>{{ item.company || item.source }} · {{ item.kind.replace("_", " ") }}</small>
          </span>
        </a>
      </li>
    </ul>
  </div>
</template>
