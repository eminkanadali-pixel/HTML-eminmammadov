<script setup lang="ts">
import type { Counts } from "@/types";
import { syncState } from "@/composables/useSync";
import AppIcon from "@/components/AppIcon.vue";
import AppLogo from "@/components/AppLogo.vue";

const props = defineProps<{
  tabs: { id: string; label: string; icon: string }[];
  active: string;
  counts: Counts;
  starredCount: number;
  status?: string;
  generatedAt?: string;
  staticMode?: boolean;
}>();

const emit = defineEmits<{
  (e: "go", id: string): void;
  (e: "sync-open"): void;
}>();

function countFor(id: string): number {
  if (id === "starred") return props.starredCount;
  return props.counts[id]?.total ?? 0;
}
</script>

<template>
  <header class="top-dock">
    <div class="dock-inner">
      <div class="brand">
        <AppLogo class="logo" />
        <div class="brand-text">
          <b>Şəxsi Köməkçi 2.0</b>
          <small>Karyera &amp; monitorinq</small>
        </div>
      </div>

      <nav class="tabs" role="tablist" aria-label="Bölmələr">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          class="tab"
          role="tab"
          :aria-selected="active === tab.id"
          :class="{ on: active === tab.id }"
          @click="emit('go', tab.id)"
        >
          <span class="tab-ico" aria-hidden="true"><AppIcon :name="tab.icon" :size="16" /></span>
          <span class="tab-label">{{ tab.label }}</span>
          <small v-if="countFor(tab.id)">{{ countFor(tab.id) }}</small>
        </button>
      </nav>

      <button
        class="dock-sync"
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
        <AppIcon name="cloud" :size="18" />
        <span class="sync-dot" aria-hidden="true"></span>
      </button>
    </div>
  </header>
</template>
