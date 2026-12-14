<script setup lang="ts">
import type { Counts } from "@/types";
import { syncState } from "@/composables/useSync";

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
  <aside class="sidebar">
    <div class="brand">
      <span class="logo">ŞK</span>
      <div>
        <b>Şəxsi Köməkçi 2.0</b>
        <small>Karyera & monitorinq</small>
      </div>
    </div>

    <span class="sidebar-label">Bölmələr</span>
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
        <span aria-hidden="true">{{ tab.icon }}</span>
        {{ tab.label }}
        <small v-if="countFor(tab.id)">{{ countFor(tab.id) }}</small>
      </button>
    </nav>

    <button
      class="sync-card"
      :class="{ on: syncState.configured, error: Boolean(syncState.error) }"
      type="button"
      title="Cihazlar arası sinxronizasiya"
      @click="emit('sync-open')"
    >
      <span class="sync-ico" aria-hidden="true">☁</span>
      <span class="sync-text">
        <b>{{ syncState.syncing ? "Sinxronlaşdırılır…" : "Sinxronizasiya" }}</b>
        <small v-if="syncState.error">Xəta: {{ syncState.error }}</small>
        <small v-else-if="syncState.configured">
          Açıq{{ syncState.lastSync ? " · " + syncState.lastSync : "" }}
        </small>
        <small v-else>Cihazlar arası eyniləşdirmə</small>
      </span>
    </button>

    <div class="sidebar-foot">
      <span><b>Status:</b> {{ status || "yüklənir" }}</span>
      <span><b>Data:</b> {{ generatedAt || "—" }}</span>
      <span>{{ staticMode ? "Statik · GitHub Pages" : "Lokal · parol qorunur" }}</span>
    </div>
  </aside>
</template>
