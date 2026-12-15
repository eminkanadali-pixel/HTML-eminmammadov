<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { dismissDeadlineAlert, getDeadlineAlerts, type DeadlineAlert } from "@/api/client";
import { STATIC_MODE } from "@/api/static";
import AppIcon from "@/components/AppIcon.vue";
import { showToast } from "@/composables/useToast";

const alerts = ref<DeadlineAlert[]>([]);
const open = ref(false);
const loading = ref(false);
const notifiedKey = "panel2_deadline_alert_seen_v1";

const urgent = computed(() => alerts.value.filter((alert) => alert.days_left <= 2).length);

async function load() {
  if (STATIC_MODE) return;
  loading.value = true;
  try {
    const data = await getDeadlineAlerts();
    alerts.value = data.items || [];
    const urgentAlerts = alerts.value.filter((alert) => alert.days_left <= 2);
    if (urgentAlerts.length) {
      const signature = urgentAlerts
        .map((a) => a.key)
        .sort()
        .join("|");
      let previous = "";
      try {
        previous = sessionStorage.getItem(notifiedKey) || "";
      } catch {
        previous = "";
      }
      if (previous !== signature) {
        const first = urgentAlerts[0];
        showToast(
          `${first.title.slice(0, 70)} — ${first.days_left === 0 ? "bu gün" : `${first.days_left} gün qalıb`}`,
          { type: "info", duration: 8000 },
        );
        try {
          sessionStorage.setItem(notifiedKey, signature);
        } catch {
          // sessionStorage əlçatmazsa susdurulur
        }
      }
    }
  } catch {
    alerts.value = [];
  } finally {
    loading.value = false;
  }
}

async function dismiss(alert: DeadlineAlert) {
  alerts.value = alerts.value.filter((item) => item.id !== alert.id);
  try {
    await dismissDeadlineAlert(alert.id);
  } catch {
    void load();
  }
}

function dueLabel(alert: DeadlineAlert): string {
  if (alert.days_left <= 0) return "bu gün";
  return `${alert.days_left} gün qalıb`;
}

let timer: ReturnType<typeof setInterval> | null = null;
onMounted(() => {
  void load();
  timer = setInterval(() => void load(), 5 * 60 * 1000);
});
onUnmounted(() => {
  if (timer) clearInterval(timer);
});
</script>

<template>
  <div v-if="!STATIC_MODE" class="deadline-alerts">
    <button
      type="button"
      class="refresh icon-only alert-button"
      :title="alerts.length ? `${alerts.length} son tarix bildirişi` : 'Son tarix bildirişi yoxdur'"
      aria-label="Son tarix bildirişləri"
      :aria-expanded="open"
      @click="open = !open"
    >
      <AppIcon name="bell" :size="17" />
      <span v-if="alerts.length" class="alert-badge" :class="{ urgent: urgent > 0 }">
        {{ alerts.length }}
      </span>
    </button>
    <div v-if="open" class="alert-popover panel" role="dialog" aria-label="Son tarix bildirişləri">
      <div class="alert-head">
        <b>Son tarix xatırlatmaları</b>
        <button type="button" class="alert-close" aria-label="Bağla" @click="open = false">
          ×
        </button>
      </div>
      <p v-if="loading" class="note">Yüklənir…</p>
      <p v-else-if="!alerts.length" class="note">Yaxın 7 gündə son tarix yoxdur.</p>
      <ul v-else class="alert-list">
        <li
          v-for="alert in alerts"
          :key="alert.id"
          class="alert-row"
          :class="{ urgent: alert.days_left <= 2 }"
        >
          <div class="alert-main">
            <b>{{ alert.title }}</b>
            <small>
              {{ alert.org || (alert.source_kind === "item" ? "Elan" : "İmkan") }} ·
              {{ alert.deadline }} · {{ dueLabel(alert) }}
            </small>
          </div>
          <a
            v-if="alert.url"
            :href="alert.url"
            target="_blank"
            rel="noopener noreferrer"
            class="alert-link"
            aria-label="Elanı aç"
          >
            <AppIcon name="external" :size="13" />
          </a>
          <button
            type="button"
            class="alert-close"
            aria-label="Bildirişi gizlət"
            @click="dismiss(alert)"
          >
            ×
          </button>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.deadline-alerts {
  position: relative;
}
.alert-button {
  position: relative;
}
.alert-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  background: var(--info);
  color: #fff;
  font-size: 10px;
  line-height: 16px;
  text-align: center;
}
.alert-badge.urgent {
  background: var(--warn);
}
.alert-popover {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  width: min(380px, 86vw);
  z-index: 60;
  padding: 12px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.35);
}
.alert-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.alert-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 320px;
  overflow: auto;
}
.alert-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 6px 0;
  border-bottom: 1px solid var(--line);
}
.alert-row.urgent b {
  color: var(--warn);
}
.alert-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.alert-main b {
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.alert-main small {
  opacity: 0.7;
  font-size: 11px;
}
.alert-link {
  color: inherit;
  opacity: 0.75;
  display: inline-flex;
  padding: 2px;
}
.alert-close {
  background: none;
  border: none;
  color: inherit;
  cursor: pointer;
  opacity: 0.7;
  font-size: 16px;
  line-height: 1;
  padding: 2px 4px;
}
</style>
