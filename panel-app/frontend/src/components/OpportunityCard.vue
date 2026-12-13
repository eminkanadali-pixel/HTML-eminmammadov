<script setup lang="ts">
import { computed } from "vue";
import type { Opportunity } from "@/types";
import { fundingLabel } from "@/lib/filter";
import { deadlineInfo, isDeadlineStale } from "@/lib/dates";
import { safeUrl } from "@/lib/url";

const props = defineProps<{ item: Opportunity; starred: boolean }>();
const emit = defineEmits<{
  (e: "toggle-star", item: Opportunity): void;
  (e: "open", item: Opportunity): void;
}>();

const deadline = computed(() => deadlineInfo(props.item.deadline));
const stale = computed(() => isDeadlineStale(props.item.deadline_checked));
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
        <button class="secondary" @click="emit('open', item)">Ətraflı</button>
        <button class="star" :class="{ on: starred }" @click="emit('toggle-star', item)">
          {{ starred ? "★" : "☆" }}
        </button>
      </div>
    </div>
    <small>
      Yoxlanılıb: {{ item.last_checked }}
      <span v-if="item.verified"> · ✅ təsdiqlənib</span>
    </small>
  </article>
</template>
