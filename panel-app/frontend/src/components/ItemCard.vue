<script setup lang="ts">
import { computed, ref } from "vue";
import type { Item } from "@/types";
import { safeUrl } from "@/lib/url";
import { aiState, askAi } from "@/composables/useAi";
import { STATIC_MODE } from "@/api/static";
import { addNote, deleteNote, getNotes, type Note } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";

const isStatic = STATIC_MODE;

const props = defineProps<{ item: Item; starred: boolean; status?: string; read?: boolean }>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
}>();

const labels: Record<string, string> = {
  "": "Müraciət",
  cv: "CV göndərdim",
  reply: "Cavab gəldi",
  interview: "Müsahibə",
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
</script>

<template>
  <article class="card item-card" :data-uid="item.uid" :class="{ read: read }">
    <div class="card-top">
      <div class="card-tags">
        <span class="kind">{{ kindLabels[item.kind] || item.kind.replace("_", " ") }}</span>
        <span v-if="item.is_new" class="new-badge">YENİ</span>
        <span
          v-if="item.match_score"
          class="match-badge"
          :title="(item.match_reasons || []).join(' · ')"
        >
          {{ item.match_score }}% uyğun
        </span>
      </div>
      <span class="date">{{ item.published || "—" }}</span>
    </div>
    <h3>
      <a
        :href="safeUrl(item.url)"
        target="_blank"
        rel="noopener noreferrer"
        @click="emit('mark-read', item)"
      >
        {{ item.title }}
      </a>
    </h3>
    <p class="meta">
      <span>{{ item.company || item.source }}</span>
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
    <div class="actions">
      <a :href="safeUrl(item.source_url || item.url)" target="_blank" rel="noopener noreferrer">
        Mənbə <AppIcon name="arrowUpRight" :size="13" />
      </a>
      <div class="action-buttons">
        <button v-if="!isStatic" class="note-btn" :class="{ on: notesOpen }" @click="toggleNotes">
          <AppIcon name="note" :size="13" /> Qeydlər<span v-if="notes.length">
            · {{ notes.length }}</span
          >
        </button>
        <button v-if="aiState.available" class="ai-btn" :class="{ on: aiOpen }" @click="openAi">
          <AppIcon name="sparkles" :size="13" /> AI
        </button>
        <button class="status-btn" :class="{ on: status }" @click="emit('cycle-status', item)">
          {{ labels[status || ""] || labels[""] }}
        </button>
        <button class="star" :class="{ on: starred }" @click="emit('toggle-star', item)">
          {{ starred ? "★" : "☆" }}
        </button>
      </div>
    </div>
    <div v-if="notesOpen" class="ai-box notes-box">
      <div class="ai-head">
        <b><AppIcon name="note" :size="14" /> Qeydlər</b>
        <button class="ai-close" aria-label="Bağla" @click="notesOpen = false">×</button>
      </div>
      <p v-if="notesLoading" class="ai-loading">Yüklənir…</p>
      <p v-else-if="notesError" class="ai-error">{{ notesError }}</p>
      <div v-else-if="notes.length" class="notes-list">
        <div v-for="note in notes" :key="note.id" class="note-item">
          <span>{{ note.body }}</span>
          <small>{{ note.updated_at }}</small>
          <button aria-label="Qeydi sil" @click="removeNote(note.id)">×</button>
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
        <button class="secondary" :disabled="noteBusy || !noteText.trim()" @click="submitNote">
          Əlavə et
        </button>
      </div>
    </div>

    <div v-if="aiOpen" class="ai-box">
      <div class="ai-head">
        <b><AppIcon name="sparkles" :size="14" /> AI köməkçi</b>
        <small>{{ aiState.model }}</small>
        <button class="ai-close" aria-label="Bağla" @click="aiOpen = false">×</button>
      </div>
      <p v-if="aiLoading" class="ai-loading">AI düşünür… (lokal model, 5–15 san)</p>
      <p v-else-if="aiError" class="ai-error">{{ aiError }}</p>
      <p v-else class="ai-text">{{ aiText }}</p>
      <div v-if="!aiLoading" class="ai-actions">
        <button class="secondary" @click="runAi('summary')">Xülasə</button>
        <button v-if="isJob" class="secondary" @click="runAi('apply')">
          {{ aiMode === "apply" ? "Müraciət mətni ✓" : "Müraciət mətni" }}
        </button>
      </div>
    </div>
  </article>
</template>
