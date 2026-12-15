<script setup lang="ts">
import { computed, ref } from "vue";
import type { Item } from "@/types";
import { safeUrl } from "@/lib/url";
import { itemDeadlineInfo } from "@/lib/dates";
import { aiState, askAi } from "@/composables/useAi";
import { STATIC_MODE } from "@/api/static";
import { addNote, deleteNote, getNotes, type Note } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";
import HighlightText from "@/components/HighlightText.vue";

const isStatic = STATIC_MODE;

const props = defineProps<{
  item: Item;
  starred: boolean;
  status?: string;
  read?: boolean;
  selectable?: boolean;
  selected?: boolean;
  focused?: boolean;
  query?: string;
}>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
  (e: "open", item: Item): void;
  (e: "toggle-select", item: Item): void;
  (e: "archive", item: Item): void;
}>();

const labels: Record<string, string> = {
  "": "Müraciət",
  preparing: "Hazırlanır",
  cv: "CV göndərdim",
  reply: "Cavab gəldi",
  interview: "Müsahibə",
  offer: "Təklif",
  no: "İmtina",
};

const kindLabels: Record<string, string> = {
  jobs_az: "İş · AZ",
  jobs_remote: "Remote",
  news_az: "Xəbər · AZ",
  news_tech: "Texno",
  learning: "Öyrənmə",
  places: "Məkan",
  all: "Bütün",
};

const aiOpen = ref(false);
const aiLoading = ref(false);
const aiMode = ref<"summary" | "apply">("summary");
const aiText = ref("");
const aiError = ref("");
const isJob = computed(() => props.item.kind.startsWith("jobs") || props.item.kind === "job");
const deadline = computed(() => itemDeadlineInfo(props.item.deadline));

async function runAi(mode: "summary" | "apply") {
  aiMode.value = mode;
  aiOpen.value = true;
  aiLoading.value = true;
  aiError.value = "";
  aiText.value = "";
  try {
    const res = await askAi({
      mode,
      kind: props.item.kind,
      title: props.item.title,
      company: props.item.company || props.item.source || "",
      source: props.item.source || "",
      location: props.item.location || "",
      salary: props.item.salary || "",
      tags: props.item.tags || "",
    });
    aiText.value = res.text || "";
    if (!aiText.value) aiError.value = "AI boş cavab qaytardı";
  } catch (cause) {
    aiError.value = cause instanceof Error ? cause.message : "AI xətası";
  } finally {
    aiLoading.value = false;
  }
}

function openAi() {
  if (aiOpen.value) aiOpen.value = false;
  else runAi("summary");
}

const notesOpen = ref(false);
const notesLoading = ref(false);
const notesError = ref("");
const notes = ref<Note[]>([]);
const noteText = ref("");
const noteBusy = ref(false);

async function loadNotes() {
  notesLoading.value = true;
  notesError.value = "";
  try {
    const data = await getNotes(props.item.uid);
    notes.value = data.items || [];
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeydlər yüklənmədi";
  } finally {
    notesLoading.value = false;
  }
}

function toggleNotes() {
  notesOpen.value = !notesOpen.value;
  if (notesOpen.value) void loadNotes();
}

async function submitNote() {
  const body = noteText.value.trim();
  if (!body || noteBusy.value) return;
  noteBusy.value = true;
  notesError.value = "";
  try {
    const data = await addNote(props.item.uid, body, "note");
    notes.value = [data.item, ...notes.value];
    noteText.value = "";
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeyd əlavə olunmadı";
  } finally {
    noteBusy.value = false;
  }
}

async function removeNote(id: number) {
  try {
    await deleteNote(id);
    notes.value = notes.value.filter((note) => note.id !== id);
  } catch (cause) {
    notesError.value = cause instanceof Error ? cause.message : "Qeyd silinmədi";
  }
}

const swipeX = ref(0);
let touchStartX = 0;
let touchStartY = 0;
let touchTracking = false;
let swiped = false;

function onTouchStart(event: TouchEvent) {
  const touch = event.touches[0];
  if (!touch) return;
  touchStartX = touch.clientX;
  touchStartY = touch.clientY;
  touchTracking = true;
  swiped = false;
}

function onTouchMove(event: TouchEvent) {
  if (!touchTracking) return;
  const touch = event.touches[0];
  if (!touch) return;
  const dx = touch.clientX - touchStartX;
  const dy = touch.clientY - touchStartY;
  if (Math.abs(dy) > Math.abs(dx) && Math.abs(dy) > 12) {
    touchTracking = false;
    swipeX.value = 0;
    return;
  }
  if (Math.abs(dx) > 12) {
    swiped = true;
    swipeX.value = Math.max(-96, Math.min(96, dx));
  }
}

function onTouchEnd() {
  if (!touchTracking && !swipeX.value) return;
  const dx = swipeX.value;
  touchTracking = false;
  swipeX.value = 0;
  if (dx > 70) {
    emit("toggle-star", props.item);
    swiped = false;
  } else if (dx < -70) {
    emit("archive", props.item);
    swiped = false;
  }
}

function onCardClick(event: MouseEvent) {
  if (swiped) {
    swiped = false;
    return;
  }
  const target = event.target as HTMLElement | null;
  if (target?.closest("a,button,input,label,.ai-box,.notes-box")) return;
  emit("open", props.item);
}
</script>

<template>
  <article
    class="card item-card"
    :data-uid="item.uid"
    :class="{ read: read, selected, focused: focused, archived: false }"
    :style="swipeX ? { transform: `translateX(${swipeX}px)` } : undefined"
    @click="onCardClick"
    @touchstart.passive="onTouchStart"
    @touchmove.passive="onTouchMove"
    @touchend="onTouchEnd"
  >
    <div class="card-top">
      <div class="card-tags">
        <label v-if="selectable" class="select-box" @click.stop>
          <input
            type="checkbox"
            :checked="selected"
            aria-label="Elanı seç"
            @change="emit('toggle-select', item)"
          />
        </label>
        <span class="kind">{{ kindLabels[item.kind] || item.kind.replace("_", " ") }}</span>
        <span v-if="item.is_new" class="new-badge">YENİ</span>
        <span v-if="item.is_closed === '1' || item.closed === 1" class="new-badge closed-badge"
          >BAĞLANIB</span
        >
        <span v-if="item.archive_source" class="match-badge">arxiv: {{ item.archive_source }}</span>
        <span
          v-if="item.match_score"
          class="match-badge"
          :title="(item.match_reasons || []).join(' · ')"
        >
          {{ item.match_score }}% uyğun
        </span>
      </div>
      <span class="card-top-right">
        <span v-if="item.deadline && deadline.label" class="dl-chip" :class="`dl-${deadline.tone}`">
          {{ deadline.label }}
        </span>
        <span class="date">{{ item.published || "—" }}</span>
      </span>
    </div>
    <h3>
      <a
        :href="safeUrl(item.url)"
        target="_blank"
        rel="noopener noreferrer"
        @click.prevent="emit('open', item)"
      >
        <HighlightText :text="item.title" :query="query" />
      </a>
    </h3>
    <p class="meta">
      <span><HighlightText :text="item.company || item.source" :query="query" /></span>
      <span v-if="item.location">· {{ item.location }}</span>
      <span v-if="item.salary">· {{ item.salary }}</span>
      <span v-if="item.employment_type">· {{ item.employment_type }}</span>
    </p>
    <p v-if="item.description" class="desc">{{ item.description }}</p>
    <p v-if="item.contact || item.company_url || item.deadline" class="extra-meta">
      <a
        v-if="item.company_url"
        :href="safeUrl(item.company_url)"
        target="_blank"
        rel="noopener noreferrer"
      >
        <AppIcon name="globe" :size="12" /> Şirkət saytı
      </a>
      <span v-if="item.contact" class="contact"
        ><AppIcon name="link" :size="12" /> {{ item.contact }}</span
      >
      <span v-if="item.deadline">Son tarix: {{ item.deadline }}</span>
    </p>
    <p class="extra-meta last-checked">
      <span>Son yoxlanma: {{ item.last_checked || item.last_seen || "—" }}</span>
    </p>
    <div class="actions">
      <a :href="safeUrl(item.url)" target="_blank" rel="noopener noreferrer" @click.stop>
        Orijinal elana keç <AppIcon name="external" :size="13" />
      </a>
      <a
        :href="safeUrl(item.source_url || item.url)"
        target="_blank"
        rel="noopener noreferrer"
        @click.stop
      >
        Mənbə <AppIcon name="arrowUpRight" :size="13" />
      </a>
      <div class="action-buttons">
        <button
          v-if="!isStatic"
          class="note-btn"
          :class="{ on: notesOpen }"
          @click.stop="toggleNotes"
        >
          <AppIcon name="note" :size="13" /> Qeydlər<span v-if="notes.length">
            · {{ notes.length }}</span
          >
        </button>
        <button
          v-if="aiState.available"
          class="ai-btn"
          :class="{ on: aiOpen }"
          @click.stop="openAi"
        >
          <AppIcon name="sparkles" :size="13" /> AI
        </button>
        <button class="status-btn" :class="{ on: status }" @click.stop="emit('cycle-status', item)">
          {{ labels[status || ""] || labels[""] }}
        </button>
        <button class="star" :class="{ on: starred }" @click.stop="emit('toggle-star', item)">
          {{ starred ? "★" : "☆" }}
        </button>
      </div>
    </div>
    <div v-if="notesOpen" class="ai-box notes-box">
      <div class="ai-head">
        <b><AppIcon name="note" :size="14" /> Qeydlər</b>
        <button class="ai-close" aria-label="Bağla" @click.stop="notesOpen = false">×</button>
      </div>
      <p v-if="notesLoading" class="ai-loading">Yüklənir…</p>
      <p v-else-if="notesError" class="ai-error">{{ notesError }}</p>
      <div v-else-if="notes.length" class="notes-list">
        <div v-for="note in notes" :key="note.id" class="note-item">
          <span>{{ note.body }}</span>
          <small>{{ note.updated_at }}</small>
          <button aria-label="Qeydi sil" @click.stop="removeNote(note.id)">×</button>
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
          @click.stop
        />
        <button class="secondary" :disabled="noteBusy || !noteText.trim()" @click.stop="submitNote">
          Əlavə et
        </button>
      </div>
    </div>
    <div v-if="aiOpen" class="ai-box">
      <div class="ai-head">
        <b><AppIcon name="sparkles" :size="14" /> AI köməkçi</b>
        <small>{{ aiState.model }}</small>
        <button class="ai-close" aria-label="Bağla" @click.stop="aiOpen = false">×</button>
      </div>
      <p v-if="aiLoading" class="ai-loading">AI düşünür… (lokal model, 5–15 san)</p>
      <p v-else-if="aiError" class="ai-error">{{ aiError }}</p>
      <p v-else class="ai-text">{{ aiText }}</p>
      <div v-if="!aiLoading" class="ai-actions">
        <button class="secondary" @click.stop="runAi('summary')">Xülasə</button>
        <button v-if="isJob" class="secondary" @click.stop="runAi('apply')">
          {{ aiMode === "apply" ? "Müraciət mətni ✓" : "Müraciət mətni" }}
        </button>
      </div>
    </div>
  </article>
</template>
<style scoped>
.closed-badge {
  background: color-mix(in srgb, var(--bad) 20%, transparent);
  color: var(--bad);
}
.last-checked {
  opacity: 0.7;
  font-size: 11px;
}
</style>
