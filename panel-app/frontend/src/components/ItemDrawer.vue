<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  addNote,
  deleteNote,
  getNotes,
  getStatusHistory,
  type Note,
  type StatusHistory,
} from "@/api/client";
import type { Item } from "@/types";
import { STATIC_MODE } from "@/api/static";
import { itemDeadlineInfo } from "@/lib/dates";
import { safeUrl } from "@/lib/url";
import { askConfirm } from "@/composables/useConfirm";
import { showToast } from "@/composables/useToast";
import AppIcon from "@/components/AppIcon.vue";
import BaseDrawer from "@/components/ui/BaseDrawer.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseBadge from "@/components/ui/BaseBadge.vue";

const props = defineProps<{
  item: Item | null;
  starred: boolean;
  status: string;
  read: boolean;
}>();
const emit = defineEmits<{
  (e: "close"): void;
  (e: "toggle-star", item: Item): void;
  (e: "set-status", item: Item, value: string): void;
  (e: "mark-read", item: Item): void;
  (e: "archive", item: Item): void;
}>();

const notes = ref<Note[]>([]);
const notesLoading = ref(false);
const notesError = ref("");
const noteText = ref("");
const noteBusy = ref(false);
const history = ref<StatusHistory[]>([]);
const isStatic = STATIC_MODE;

const STATUS_OPTIONS = [
  { value: "", label: "Status yoxdur" },
  { value: "preparing", label: "Hazırlanır" },
  { value: "cv", label: "Göndərilib" },
  { value: "reply", label: "Cavab gəldi" },
  { value: "interview", label: "Müsahibə" },
  { value: "offer", label: "Təklif" },
  { value: "no", label: "Rədd" },
];
const STATUS_LABELS: Record<string, string> = Object.fromEntries(
  STATUS_OPTIONS.filter((o) => o.value).map((o) => [o.value, o.label]),
);

const deadline = computed(() => (props.item ? itemDeadlineInfo(props.item.deadline) : null));

const timeline = computed(() => {
  if (!props.item) return [];
  const uid = props.item.uid;
  const entries: { id: string; ts: string; kind: "status" | "note"; text: string }[] = [];
  for (const row of history.value.filter((entry) => entry.uid === uid)) {
    entries.push({
      id: `s-${row.id}`,
      ts: row.ts || "",
      kind: "status",
      text: `Status: ${STATUS_LABELS[row.value] || row.value || "silindi"}`,
    });
  }
  for (const note of notes.value) {
    entries.push({
      id: `n-${note.id}`,
      ts: note.updated_at || note.created_at,
      kind: "note",
      text: note.body,
    });
  }
  return entries.sort((a, b) => (a.ts < b.ts ? 1 : a.ts > b.ts ? -1 : 0)).slice(0, 12);
});

async function loadDrawerData(item: Item) {
  if (typeof window !== "undefined") {
    try {
      history.value = await getStatusHistory();
    } catch {
      history.value = [];
    }
  }
  if (isStatic) {
    notes.value = [];
    return;
  }
  notesLoading.value = true;
  notesError.value = "";
  try {
    const data = await getNotes(item.uid);
    notes.value = data.items || [];
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeydlər yüklənmədi";
    notes.value = [];
  } finally {
    notesLoading.value = false;
  }
}

watch(
  () => props.item?.uid,
  () => {
    noteText.value = "";
    if (props.item) void loadDrawerData(props.item);
    else {
      notes.value = [];
      history.value = [];
    }
  },
  { immediate: true },
);

async function submitNote() {
  if (!props.item) return;
  const body = noteText.value.trim();
  if (!body || noteBusy.value) return;
  noteBusy.value = true;
  notesError.value = "";
  try {
    const data = await addNote(props.item.uid, body, "note");
    notes.value = [data.item, ...notes.value];
    noteText.value = "";
    showToast("Qeyd əlavə olundu", { type: "success" });
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeyd əlavə olunmadı";
  } finally {
    noteBusy.value = false;
  }
}

async function removeNote(id: number) {
  const ok = await askConfirm({
    title: "Qeydi silmək istəyirsiniz?",
    message: "Silinən qeyd geri qaytarıla bilməz.",
    confirmLabel: "Sil",
    danger: true,
  });
  if (!ok) return;
  try {
    await deleteNote(id);
    notes.value = notes.value.filter((note) => note.id !== id);
    showToast("Qeyd silindi", { type: "success" });
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeyd silinmədi";
  }
}
</script>

<template>
  <BaseDrawer
    :open="Boolean(item)"
    :title="item?.title || 'Elan'"
    width="min(560px, 96vw)"
    @close="emit('close')"
  >
    <template #title>
      <div v-if="item" class="drawer-item-head">
        <div class="card-tags">
          <span class="kind">{{ item.kind.replace("_", " ") }}</span>
          <span v-if="item.is_new" class="new-badge">YENİ</span>
          <BaseBadge v-if="item.match_score" tone="info">{{ item.match_score }}% uyğun</BaseBadge>
        </div>
        <h2>{{ item.title }}</h2>
        <p class="meta">
          <span>{{ item.company || item.source }}</span>
          <span v-if="item.location">· {{ item.location }}</span>
          <span v-if="item.salary">· {{ item.salary }}</span>
          <span v-if="item.employment_type">· {{ item.employment_type }}</span>
        </p>
      </div>
    </template>

    <template v-if="item">
      <div class="drawer-facts">
        <div class="fact">
          <small>Mənbə</small>
          <b>{{ item.source || "—" }}</b>
        </div>
        <div class="fact">
          <small>Yerləşmə</small>
          <b>{{ item.location || "—" }}</b>
        </div>
        <div class="fact">
          <small>Tarix</small>
          <b>{{ item.published || "—" }}</b>
        </div>
        <div class="fact">
          <small>Son tarix</small>
          <b v-if="item.deadline" class="dl-chip" :class="`dl-${deadline?.tone}`">
            {{ item.deadline }}<template v-if="deadline?.label"> · {{ deadline.label }}</template>
          </b>
          <b v-else>—</b>
        </div>
      </div>

      <p v-if="item.description" class="drawer-desc">{{ item.description }}</p>

      <div class="drawer-links">
        <a
          class="ui-btn ui-btn-primary"
          :href="safeUrl(item.url)"
          target="_blank"
          rel="noopener noreferrer"
        >
          <AppIcon name="external" :size="15" /> Elana bax
        </a>
        <a
          v-if="item.company_url"
          class="ui-btn"
          :href="safeUrl(item.company_url)"
          target="_blank"
          rel="noopener noreferrer"
        >
          <AppIcon name="globe" :size="15" /> Şirkət saytı
        </a>
        <a
          class="ui-btn ui-btn-ghost"
          :href="safeUrl(item.source_url || item.url)"
          target="_blank"
          rel="noopener noreferrer"
        >
          <AppIcon name="link" :size="15" /> Mənbə
        </a>
      </div>
      <p v-if="item.contact" class="drawer-contact">
        <AppIcon name="link" :size="13" /> {{ item.contact }}
      </p>

      <section class="drawer-section">
        <h3>Müraciət statusu</h3>
        <div class="status-pills" role="group" aria-label="Müraciət statusu">
          <button
            v-for="option in STATUS_OPTIONS"
            :key="option.value"
            type="button"
            class="ui-chip"
            :class="{ active: (status || '') === option.value }"
            :aria-pressed="(status || '') === option.value"
            @click="emit('set-status', item, option.value)"
          >
            {{ option.label }}
          </button>
        </div>
        <div class="drawer-quick">
          <BaseButton
            :variant="starred ? 'primary' : 'secondary'"
            :icon="starred ? 'star' : 'star'"
            size="sm"
            @click="emit('toggle-star', item)"
          >
            {{ starred ? "Ulduzdan çıxar" : "Ulduzla" }}
          </BaseButton>
          <BaseButton v-if="!read" size="sm" icon="check" @click="emit('mark-read', item)">
            Oxunmuş kimi işarələ
          </BaseButton>
          <BaseButton size="sm" icon="archive" @click="emit('archive', item)">Arxivlə</BaseButton>
        </div>
      </section>

      <section class="drawer-section">
        <h3><AppIcon name="note" :size="15" /> Qeydlər</h3>
        <p v-if="isStatic" class="note">
          Qeydlər yalnız lokal masaüstü/browser rejimində saxlanılır.
        </p>
        <template v-else>
          <p v-if="notesLoading" class="note">Yüklənir…</p>
          <p v-else-if="notesError" class="state error">{{ notesError }}</p>
          <div v-else-if="notes.length" class="notes-list">
            <div v-for="note in notes" :key="note.id" class="note-item">
              <span>{{ note.body }}</span>
              <small>{{ note.updated_at }}</small>
              <button type="button" aria-label="Qeydi sil" @click="removeNote(note.id)">×</button>
            </div>
          </div>
          <p v-else class="note">Hələ qeyd yoxdur.</p>
          <div class="note-form">
            <input
              v-model="noteText"
              class="note-input"
              maxlength="2000"
              placeholder="Qeyd yaz… (müsahibə, əlaqə, tapşırıq)"
              @keyup.enter="submitNote"
            />
            <BaseButton
              size="sm"
              :loading="noteBusy"
              :disabled="!noteText.trim()"
              @click="submitNote"
            >
              Əlavə et
            </BaseButton>
          </div>
        </template>
      </section>

      <section v-if="timeline.length" class="drawer-section">
        <h3>Müraciət tarixçəsi</h3>
        <ol class="timeline">
          <li v-for="entry in timeline" :key="entry.id" :class="`tl-${entry.kind}`">
            <span class="tl-dot" aria-hidden="true"></span>
            <span class="tl-body">
              <span>{{ entry.text }}</span>
              <small>{{ entry.ts }}</small>
            </span>
          </li>
        </ol>
      </section>
    </template>

    <template #footer>
      <BaseButton variant="ghost" size="sm" @click="emit('close')">Bağla</BaseButton>
    </template>
  </BaseDrawer>
</template>
