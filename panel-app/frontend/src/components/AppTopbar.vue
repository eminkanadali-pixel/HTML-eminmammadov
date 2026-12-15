<script setup lang="ts">
import { computed, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import DeadlineNotifications from "@/components/DeadlineNotifications.vue";
import type { Health } from "@/types";

const props = defineProps<{
  title: string;
  subtitle: string;
  status?: string;
  health?: Health | null;
  sectionCount?: number;
  updating: boolean;
  isLight: boolean;
  compact: boolean;
  animations?: boolean;
  authRequired: boolean;
  search: string;
}>();

const emit = defineEmits<{
  (e: "update:search", value: string): void;
  (e: "refresh"): void;
  (e: "theme"): void;
  (e: "density"): void;
  (e: "motion-toggle"): void;
  (e: "logout"): void;
  (e: "sync"): void;
  (e: "profile"): void;
  (e: "help"): void;
}>();

const searchEl = ref<HTMLInputElement | null>(null);
const statusOpen = ref(false);

const statusLabel = computed(() => {
  if (!props.status) return "Yüklənir";
  return props.status.toLowerCase() === "ok" ? "OK" : props.status.toUpperCase();
});
const statusClass = computed(() => {
  if (!props.status) return "loading";
  return props.status.toLowerCase() === "ok" ? "ok" : "degraded";
});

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
      <DeadlineNotifications />

      <div class="status-wrap" @keydown.esc="statusOpen = false">
        <button
          type="button"
          class="status"
          :class="[statusClass, { open: statusOpen }]"
          :aria-expanded="statusOpen"
          aria-haspopup="true"
          aria-controls="status-pop"
          aria-describedby="status-pop"
          :title="`Sistem statusu: ${statusLabel}`"
          @click="statusOpen = !statusOpen"
        >
          <span class="status-dot" aria-hidden="true"></span>
          {{ statusLabel }}
        </button>
        <div id="status-pop" class="status-pop" :class="{ open: statusOpen }">
          <div class="status-pop-head">
            <AppIcon name="shield" :size="14" />
            <b>{{ statusLabel }}</b>
          </div>
          <div class="status-pop-row">
            <span class="sp-label"><AppIcon name="database" :size="13" /> DB</span>
            <b>{{ health?.database || "—" }}</b>
          </div>
          <div class="status-pop-row">
            <span class="sp-label"><AppIcon name="clock" :size="13" /> Son data</span>
            <b>{{ health?.generated_at || "—" }}</b>
          </div>
          <div class="status-pop-row">
            <span class="sp-label"><AppIcon name="layers" :size="13" /> İşlək bölmə</span>
            <b>{{ sectionCount ?? "—" }}</b>
          </div>
        </div>
      </div>

      <button class="refresh" :disabled="updating" title="Məlumatı yenilə" @click="emit('refresh')">
        <AppIcon name="refresh" :size="16" :class="{ spin: updating }" />
        <span class="refresh-label">{{ updating ? "Yenilənir" : "Yenilə" }}</span>
      </button>
      <button
        class="refresh icon-only"
        :class="{ 'is-off': animations === false }"
        type="button"
        :title="animations === false ? 'Animasiyanı aç' : 'Animasiyanı söndür'"
        :aria-label="animations === false ? 'Animasiyanı aç' : 'Animasiyanı söndür'"
        :aria-pressed="animations === false"
        @click="emit('motion-toggle')"
      >
        <AppIcon :name="animations === false ? 'play' : 'pause'" :size="16" />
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
