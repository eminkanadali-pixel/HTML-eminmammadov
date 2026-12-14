<script setup lang="ts">
import { computed, ref } from "vue";
import type { Opportunity } from "@/types";
import { fundingLabel } from "@/lib/filter";
import { deadlineInfo, isDeadlineStale } from "@/lib/dates";
import { safeUrl } from "@/lib/url";
import { aiState, askAi } from "@/composables/useAi";

const props = defineProps<{ item: Opportunity; starred: boolean }>();
const emit = defineEmits<{
  (e: "toggle-star", item: Opportunity): void;
  (e: "open", item: Opportunity): void;
}>();

const deadline = computed(() => deadlineInfo(props.item.deadline));
const stale = computed(() => isDeadlineStale(props.item.deadline_checked));

const aiOpen = ref(false);
const aiLoading = ref(false);
const aiMode = ref<"summary" | "apply">("summary");
const aiText = ref("");
const aiError = ref("");

function aiPayload(mode: "summary" | "apply") {
  const item = props.item;
  const location = [item.country, item.city].filter(Boolean).join(" · ");
  const tags = [
    ...item.levels,
    fundingLabel(item.funding_type),
    item.category || "",
    item.employment_type || "",
    item.language || "",
  ]
    .filter(Boolean)
    .join(", ");
  return {
    mode,
    kind: item.kind,
    title: item.title,
    company: item.organization,
    source: item.source_name,
    location,
    tags,
    description: (item.description || "").slice(0, 1400),
  };
}

async function runAi(mode: "summary" | "apply") {
  aiMode.value = mode;
  aiOpen.value = true;
  aiLoading.value = true;
  aiError.value = "";
  aiText.value = "";
  try {
    const res = await askAi(aiPayload(mode));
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
</script>

<template>
  <article class="card opportunity-card" :data-deadline="deadline.kind">
    <div class="card-top">
      <span class="kind" :class="item.kind">
        {{ item.kind === "job" ? "Xaricdə iş" : "Xaricdə təhsil" }}
      </span>
      <span class="country">{{ item.country }}</span>
    </div>
    <h3>
      <a :href="safeUrl(item.official_url)" target="_blank" rel="noopener noreferrer">
        {{ item.title }}
      </a>
    </h3>
    <p class="org">
      {{ item.organization }}<span v-if="item.city"> · {{ item.city }}</span>
    </p>
    <p class="desc">{{ item.description }}</p>
    <div class="chips">
      <span class="chip">{{ fundingLabel(item.funding_type) }}</span>
      <span class="chip" v-for="level in item.levels" :key="level">{{ level }}</span>
      <span class="chip" v-if="item.employment_type">{{ item.employment_type }}</span>
      <span class="chip" v-if="item.visa_sponsorship">Viza: {{ item.visa_sponsorship }}</span>
      <span v-if="deadline.kind !== 'none'" class="chip deadline" :class="'d-' + deadline.kind">
        {{ deadline.label }}
      </span>
      <a
        v-if="deadline.days === null"
        class="chip deadline-check"
        :href="safeUrl(item.deadline_url || item.official_url)"
        target="_blank"
        rel="noopener noreferrer"
      >
        Rəsmi səhifədə yoxla ↗
      </a>
      <span v-if="stale" class="chip stale">Yenilənmə lazımdır</span>
    </div>
    <div class="actions">
      <a
        :href="safeUrl(item.source_url || item.official_url)"
        target="_blank"
        rel="noopener noreferrer"
      >
        Rəsmi mənbə ↗
      </a>
      <div class="action-buttons">
        <button v-if="aiState.available" class="ai-btn" :class="{ on: aiOpen }" @click="openAi">
          ✨ AI
        </button>
        <button class="secondary" @click="emit('open', item)">Ətraflı</button>
        <button class="star" :class="{ on: starred }" @click="emit('toggle-star', item)">
          {{ starred ? "★" : "☆" }}
        </button>
      </div>
    </div>
    <div v-if="aiOpen" class="ai-box">
      <div class="ai-head">
        <b>✨ AI köməkçi</b>
        <small>{{ aiState.model }}</small>
        <button class="ai-close" aria-label="Bağla" @click="aiOpen = false">×</button>
      </div>
      <p v-if="aiLoading" class="ai-loading">AI düşünür… (lokal model, 5–15 san)</p>
      <p v-else-if="aiError" class="ai-error">{{ aiError }}</p>
      <p v-else class="ai-text">{{ aiText }}</p>
      <div v-if="!aiLoading" class="ai-actions">
        <button class="secondary" @click="runAi('summary')">Xülasə</button>
        <button class="secondary" @click="runAi('apply')">
          {{
            aiMode === "apply"
              ? "Mətni yenilə ✓"
              : item.kind === "job"
                ? "Müraciət mətni"
                : "Motivasiya mətni"
          }}
        </button>
      </div>
    </div>
    <small>
      Yoxlanılıb: {{ item.last_checked }}
      <span v-if="item.verified"> · ✅ təsdiqlənib</span>
    </small>
  </article>
</template>
