<script setup lang="ts">
import { ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";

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
  (e: "profile"): void;
  (e: "help"): void;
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
      <span class="title-spark" aria-hidden="true"></span>
      <div>
        <h1>{{ title }}</h1>
        <small>{{ subtitle }}</small>
      </div>
    </div>

    <div class="search-wrap">
      <AppIcon name="search" :size="16" class="search-ico" />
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
        <AppIcon name="refresh" :size="16" :class="{ spin: updating }" />
        <span class="refresh-label">{{ updating ? "Yenilənir" : "Yenilə" }}</span>
      </button>
      <button
        class="refresh icon-only"
        :title="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
        :aria-label="isLight ? 'Qaranlıq rejim' : 'İşıqlı rejim'"
        @click="emit('theme')"
      >
        <AppIcon :name="isLight ? 'moon' : 'sun'" :size="17" />
      </button>
      <button
        class="refresh icon-only"
        :title="compact ? 'Geniş rejim' : 'Sıx rejim'"
        :aria-label="compact ? 'Geniş rejim' : 'Sıx rejim'"
        :aria-pressed="compact"
        @click="emit('density')"
      >
        <AppIcon :name="compact ? 'grid' : 'rows'" :size="17" />
      </button>
      <button
        class="refresh icon-only"
        title="Qısayollar (?)"
        aria-label="Qısayollar"
        @click="emit('help')"
      >
        <AppIcon name="help" :size="17" />
      </button>
      <button
        class="refresh icon-only"
        title="CV profili"
        aria-label="CV profili"
        @click="emit('profile')"
      >
        <AppIcon name="user" :size="17" />
      </button>
      <button
        class="refresh icon-only"
        title="Sinxronizasiya"
        aria-label="Sinxronizasiya"
        @click="emit('sync')"
      >
        <AppIcon name="cloud" :size="17" />
      </button>
      <button
        v-if="authRequired"
        class="refresh icon-only"
        title="Çıxış"
        aria-label="Çıxış"
        @click="emit('logout')"
      >
        <AppIcon name="logout" :size="17" />
      </button>
    </div>
  </header>
</template>
