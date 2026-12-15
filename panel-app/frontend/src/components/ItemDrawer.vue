<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  addNote,
  deleteNote,
  getItemSnapshot,
  getNotes,
  getStatusHistory,
  saveItemSnapshot,
  type ItemSnapshot,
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
const snapshot = ref<ItemSnapshot | null>(null);
const snapshotLoading = ref(false);
const snapshotOpen = ref(false);
const SNAPSHOT_KEY = "panel2_item_snapshots_v1";

async function loadSnapshot(item: Item) {
  snapshot.value = null;
  snapshotOpen.value = false;
  if (isStatic) {
    try {
      const stored = JSON.parse(localStorage.getItem(SNAPSHOT_KEY) || "{}") as Record<
        string,
        ItemSnapshot
      >;
      snapshot.value = stored[item.uid] || null;
      if (!snapshot.value) {
        snapshot.value = {
          uid: item.uid,
          title: item.title,
          kind: item.kind,
          company: item.company || "",
          source: item.source || "",
          url: item.url || "",
          deadline: item.deadline || "",
          content_text: item.description || "",
          content_source: "metadata",
          item,
          fetched_at: new Date().toISOString().slice(0, 16).replace("T", " "),
          updated_at: new Date().toISOString().slice(0, 16).replace("T", " "),
        };
        stored[item.uid] = snapshot.value;
        localStorage.setItem(SNAPSHOT_KEY, JSON.stringify(stored));
      }
    } catch {
      snapshot.value = null;
    }
    return;
  }
  snapshotLoading.value = true;
  try {
    try {
      const existing = await getItemSnapshot(item.uid);
      snapshot.value = existing.snapshot;
    } catch {
      const created = await saveItemSnapshot(item.uid, { fetchContent: true });
      snapshot.value = created.snapshot;
    }
    if (!snapshot.value?.content_text) {
      try {
        const created = await saveItemSnapshot(item.uid, { fetchContent: true });
        snapshot.value = created.snapshot;
      } catch {
        // metadata snapshot kifayətdir
      }
    }
  } catch {
    snapshot.value = null;
  } finally {
    snapshotLoading.value = false;
  }
}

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
    if (props.item) {
      void loadDrawerData(props.item);
      void loadSnapshot(props.item);
    } else {
      notes.value = [];
      history.value = [];
      snapshot.value = null;
      snapshotOpen.value = false;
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
          <BaseBadge v-if="item.is_closed === '1' || item.closed === 1" tone="danger"
            >BAĞLANIB</BaseBadge
          >
          <BaseBadge v-if="item.archive_source" tone="warn"
            >arxiv mənbə: {{ item.archive_source }}</BaseBadge
          >
          <BaseBadge v-if="item.offline || snapshot" tone="success">Oflayn nüsxə</BaseBadge>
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
          <small>Son yoxlanma</small>
          <b>{{ item.last_checked || item.last_seen || "—" }}</b>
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

      <section class="drawer-section offline-section">
        <div class="offline-head">
          <h3>Oflayn nüsxə</h3>
          <span class="offline-state">
            {{
              snapshotLoading ? "Yüklənir…" : snapshot?.content_text ? "Saxlanılıb" : "Hazırlanır"
            }}
          </span>
        </div>
        <p class="note">Elan mənbədən silinsə belə bu nüsxə panelin yaddaşında qalır.</p>
        <BaseButton v-if="snapshot" size="sm" icon="database" @click="snapshotOpen = !snapshotOpen">
          {{ snapshotOpen ? "Nüsxəni gizlət" : "Oflayn nüsxəni aç" }}
        </BaseButton>
        <div v-if="snapshotOpen && snapshot" class="offline-copy">
          <p v-if="snapshot.content_text">{{ snapshot.content_text }}</p>
          <p v-else class="note">Səhifə mətni əldə edilmədi; elanın əsas məlumatları saxlanılıb.</p>
          <small>
            {{ snapshot.fetched_at }} ·
            {{ snapshot.content_source === "page" ? "səhifədən" : "elan məlumatından" }}
          </small>
        </div>
      </section>

      <div class="drawer-links">
        <a
          class="ui-btn ui-btn-primary"
          :href="safeUrl(item.url)"
          target="_blank"
          rel="noopener noreferrer"
        >
          <AppIcon name="external" :size="15" /> Orijinal elana keç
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

<style scoped>
.offline-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}
.offline-state {
  font-size: 11px;
  opacity: 0.7;
}
.offline-copy {
  margin-top: 10px;
  padding: 10px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--s3) 55%, transparent);
  border: 1px solid var(--line);
  max-height: 260px;
  overflow: auto;
}
.offline-copy p {
  margin: 0 0 8px;
  white-space: pre-wrap;
  line-height: 1.5;
}
.offline-copy small {
  opacity: 0.65;
  font-size: 11px;
}
</style>
