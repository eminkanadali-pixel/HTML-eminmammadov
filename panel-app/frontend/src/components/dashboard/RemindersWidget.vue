<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  createReminder,
  deleteReminder,
  getReminders,
  updateReminder,
  type Reminder,
} from "@/api/client";
import { STATIC_MODE } from "@/api/static";
import { askConfirm } from "@/composables/useConfirm";
import { showToast } from "@/composables/useToast";
import AppIcon from "@/components/AppIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";

const props = defineProps<{ dataVersion?: number }>();
const emit = defineEmits<{ (e: "changed"): void }>();

const isStatic = STATIC_MODE;
const reminders = ref<Reminder[]>([]);
const loading = ref(false);
const error = ref("");
const title = ref("");
const dueAt = ref(defaultDue());
const busy = ref(false);

function defaultDue(): string {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  date.setHours(10, 0, 0, 0);
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}T10:00`;
}

async function load() {
  if (isStatic) {
    reminders.value = [];
    return;
  }
  loading.value = true;
  error.value = "";
  try {
    const data = await getReminders(false);
    reminders.value = data.items || [];
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Xatırlatmalar yüklənmədi";
  } finally {
    loading.value = false;
  }
}

async function add() {
  const clean = title.value.trim();
  if (!clean || busy.value) return;
  busy.value = true;
  try {
    const res = await createReminder({ title: clean, due_at: dueAt.value });
    reminders.value = [res.item, ...reminders.value];
    title.value = "";
    showToast("Xatırlatma əlavə olundu", { type: "success" });
    emit("changed");
  } catch (cause) {
    showToast(cause instanceof Error ? cause.message : "Xatırlatma əlavə olunmadı", {
      type: "error",
    });
  } finally {
    busy.value = false;
  }
}

async function toggle(reminder: Reminder) {
  try {
    const res = await updateReminder(reminder.id, { done: !reminder.done });
    reminders.value = reminders.value
      .map((item) => (item.id === reminder.id ? res.item : item))
      .filter((item) => !item.done);
    emit("changed");
  } catch {
    showToast("Xatırlatma yenilənmədi", { type: "error" });
  }
}

async function remove(reminder: Reminder) {
  const ok = await askConfirm({
    title: "Xatırlatmanı silmək istəyirsiniz?",
    message: reminder.title,
    confirmLabel: "Sil",
    danger: true,
  });
  if (!ok) return;
  try {
    await deleteReminder(reminder.id);
    reminders.value = reminders.value.filter((item) => item.id !== reminder.id);
    emit("changed");
  } catch {
    showToast("Xatırlatma silinmədi", { type: "error" });
  }
}

onMounted(load);
watch(() => props.dataVersion, load);
const list = computed(() => reminders.value.slice(0, 6));
</script>

<template>
  <div class="widget-body">
    <p v-if="isStatic" class="note">Xatırlatmalar yalnız lokal tətbiqdə saxlanılır.</p>
    <template v-else>
      <div v-if="!loading && !error" class="reminder-form">
        <input
          v-model="title"
          class="note-input"
          maxlength="200"
          placeholder="Yeni xatırlatma…"
          aria-label="Xatırlatma başlığı"
          @keyup.enter="add"
        />
        <input
          v-model="dueAt"
          class="note-input reminder-date"
          type="datetime-local"
          aria-label="Xatırlatma vaxtı"
        />
        <BaseButton size="sm" icon="plus" :loading="busy" :disabled="!title.trim()" @click="add">
          Əlavə et
        </BaseButton>
      </div>
      <div v-if="loading" class="ws-skel" aria-busy="true">
        <span class="sr-only">Xatırlatmalar yüklənir…</span>
        <div v-for="n in 2" :key="n" class="ws-skel-row">
          <div class="sk sk-check"></div>
          <div class="ws-skel-col">
            <div class="sk sk-line w70"></div>
            <div class="sk sk-line w40"></div>
          </div>
        </div>
      </div>
      <div v-else-if="error" class="widget-error" role="alert">
        <AppIcon name="cloud" :size="22" />
        <p>{{ error }}</p>
        <BaseButton size="sm" icon="refresh" @click="load">Yenidən cəhd et</BaseButton>
      </div>
      <div v-else-if="!list.length" class="widget-empty">
        <AppIcon name="bell" :size="24" />
        <b>Aktiv xatırlatma yoxdur</b>
        <p>Yuxarıdakı formdan yeni xatırlatma əlavə edə bilərsiniz.</p>
      </div>
      <ul v-else class="reminder-list">
        <li v-for="reminder in list" :key="reminder.id" class="reminder-row">
          <button
            type="button"
            class="reminder-check"
            :aria-label="reminder.title + ' tamamlandı'"
            @click="toggle(reminder)"
          >
            <AppIcon name="check" :size="13" />
          </button>
          <span class="reminder-main">
            <b>{{ reminder.title }}</b>
            <small>{{ reminder.due_at }}</small>
          </span>
          <button
            type="button"
            class="reminder-del"
            aria-label="Xatırlatmanı sil"
            @click="remove(reminder)"
          >
            ×
          </button>
        </li>
      </ul>
    </template>
  </div>
</template>
