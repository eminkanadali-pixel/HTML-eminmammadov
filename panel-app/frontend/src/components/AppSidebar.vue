<script setup lang="ts">
import { computed } from "vue";
import type { Counts } from "@/types";
import { syncState } from "@/composables/useSync";
import AppIcon from "@/components/AppIcon.vue";
import AppLogo from "@/components/AppLogo.vue";

const props = defineProps<{
  tabs: { id: string; label: string; icon: string; group?: string }[];
  active: string;
  counts: Counts;
  starredCount: number;
  status?: string;
  generatedAt?: string;
  staticMode?: boolean;
  collapsed?: boolean;
}>();
const emit = defineEmits<{
  (e: "go", id: string): void;
  (e: "sync-open"): void;
  (e: "toggle-collapse"): void;
}>();

const grouped = computed(() => {
  const map = new Map<string, { id: string; label: string; icon: string; group?: string }[]>();
  for (const tab of props.tabs) {
    const key = tab.group || "Digər";
    if (!map.has(key)) map.set(key, []);
    map.get(key)!.push(tab);
  }
  return [...map.entries()].map(([name, items]) => ({ name, items }));
});

function countFor(id: string): number {
  if (id === "starred") return props.starredCount;
  return props.counts[id]?.total ?? 0;
}
</script>

<template>
  <aside class="sidebar" :class="{ collapsed, 'is-static': staticMode }">
    <div class="sidebar-head">
      <div class="brand">
        <AppLogo class="logo" />
        <div class="brand-text">
          <b>Şəxsi Köməkçi 2.0</b>
          <small>Karyera &amp; monitorinq</small>
        </div>
      </div>
      <button
        class="sidebar-collapse"
        type="button"
        :aria-label="collapsed ? 'Yan paneli aç' : 'Yan paneli yığ'"
        :title="collapsed ? 'Yan paneli aç' : 'Yan paneli yığ'"
        @click="emit('toggle-collapse')"
      >
        <AppIcon :name="collapsed ? 'chevronRight' : 'chevronLeft'" :size="16" />
      </button>
    </div>

    <nav class="side-groups" aria-label="Bölmələr">
      <div v-for="group in grouped" :key="group.name" class="side-group">
        <div class="side-group-title">{{ group.name }}</div>
        <div class="side-tabs" role="tablist" :aria-label="group.name">
          <button
            v-for="tab in group.items"
            :key="tab.id"
            class="tab"
            type="button"
            role="tab"
            :aria-selected="active === tab.id"
            :aria-label="tab.label"
            :title="collapsed ? tab.label : undefined"
            :class="{ on: active === tab.id }"
            @click="emit('go', tab.id)"
          >
            <span class="tab-ico" aria-hidden="true"><AppIcon :name="tab.icon" :size="17" /></span>
            <span class="tab-label">{{ tab.label }}</span>
            <small v-if="countFor(tab.id)">{{ countFor(tab.id) }}</small>
          </button>
        </div>
      </div>
    </nav>

    <div class="side-foot">
      <button
        class="side-sync"
        :class="{
          on: syncState.configured,
          error: Boolean(syncState.error),
          busy: syncState.syncing,
        }"
        type="button"
        :title="
          syncState.configured
            ? 'Sinxronizasiya açıqdır' + (syncState.lastSync ? ' · ' + syncState.lastSync : '')
            : 'Cihazlar arası sinxronizasiya'
        "
        aria-label="Sinxronizasiya"
        @click="emit('sync-open')"
      >
        <AppIcon name="cloud" :size="17" />
        <span class="side-sync-label">Sinxronizasiya</span>
        <span class="sync-dot" aria-hidden="true"></span>
      </button>
      <div class="side-meta" :class="status">
        <span class="side-meta-dot" aria-hidden="true"></span>
        <span>{{ status || "yüklənir" }}</span>
        <small v-if="generatedAt">{{ generatedAt }}</small>
      </div>
    </div>
  </aside>
</template>
