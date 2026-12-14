<script setup lang="ts">
import { ref } from "vue";

defineProps<{
  title: string;
  subtitle: string;
  status?: string;
  updating: boolean;
  isLight: boolean;
  compact: boolean;
  authRequired: boolean;
  search: string;
}>();

const emit = defineEmits<{
  (e: "update:search", value: string): void;
  (e: "refresh"): void;
  (e: "theme"): void;
  (e: "density"): void;
  (e: "logout"): void;
  (e: "sync"): void;
}>();

const searchEl = ref<HTMLInputElement | null>(null);

function focusSearch() {
  searchEl.value?.focus();
}

function onSearch(event: Event) {
  emit("update:search", (event.target as HTMLInputElement).value);
}

defineExpose({ focusSearch });
</script>

<template>
  <header class="topbar">
    <div class="topbar-title">
      <h1>{{ title }}</h1>
      <small>{{ subtitle }}</small>
    </div>

    <div class="search-wrap">
      <input
        ref="searchEl"
        :value="search"
        class="search"
        placeholder="Axtar… (Ctrl+K, /)"
        aria-label="Elanlarda axtarış"
        @input="onSearch"
      />
      <span class="search-hint" aria-hidden="true">Ctrl K</span>
    </div>

    <div class="top-actions">
      <span class="status" :class="status">{{ status || "yüklənir" }}</span>
      <button class="refresh" :disabled="updating" title="Məlumatı yenilə" @click="emit('refresh')">
        <span aria-hidden="true">{{ updating ? "⏳" : "↻" }}</span>
        <span class="refresh-label">{{ updating ? "Yenilənir" : "Yenilə" }}</span>
      </button>
      <button
        class="refresh"
        :title="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
        :aria-label="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
        @click="emit('theme')"
      >
        {{ isLight ? "🌙" : "☀" }}
      </button>
      <button
        class="refresh"
        :title="compact ? 'Geniş rejim' : 'Sıx rejim'"
        :aria-label="compact ? 'Geniş rejim' : 'Sıx rejim'"
        :aria-pressed="compact"
        @click="emit('density')"
      >
        {{ compact ? "▤" : "▥" }}
      </button>
      <button
        class="refresh"
        title="Sinxronizasiya"
        aria-label="Sinxronizasiya"
        @click="emit('sync')"
      >
        ☁
      </button>
      <button
        v-if="authRequired"
        class="refresh"
        title="Çıxış"
        aria-label="Çıxış"
        @click="emit('logout')"
      >
        ⎋
      </button>
    </div>
  </header>
</template>
