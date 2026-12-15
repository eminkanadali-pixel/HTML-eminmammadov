<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { getItems } from "@/api/client";
import type { Item } from "@/types";
import { safeUrl } from "@/lib/url";
import AppIcon from "@/components/AppIcon.vue";

const props = defineProps<{ dataVersion?: number }>();

const loading = ref(false);
const items = ref<Item[]>([]);

async function load() {
  loading.value = true;
  try {
    items.value = await getItems("all", "", { onlyNew: true, limit: 5 });
  } catch {
    items.value = [];
  } finally {
    loading.value = false;
  }
}

onMounted(load);
watch(() => props.dataVersion, load);
</script>

<template>
  <div class="widget-body">
    <p v-if="loading" class="note">Yüklənir…</p>
    <p v-else-if="!items.length" class="note">Yeni elan yoxdur.</p>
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
