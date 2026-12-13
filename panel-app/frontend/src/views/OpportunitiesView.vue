<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import OpportunityCard from "@/components/OpportunityCard.vue";
import { getOpportunities } from "@/api/client";
import { matchesOpportunity, fundingLabel } from "@/lib/filter";
import type { Opportunity } from "@/types";

const props = defineProps<{
  kind: "job" | "education";
  title: string;
  q: string;
  starredIds: Set<string>;
}>();
const emit = defineEmits<{ (e: "toggle-star", item: Opportunity): void }>();

const all = ref<Opportunity[]>([]);
const loading = ref(false);
const error = ref("");
const country = ref("");
const level = ref("");
const funding = ref("");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    all.value = await getOpportunities(props.kind);
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "API xətası";
    all.value = [];
  } finally {
    loading.value = false;
  }
}

onMounted(load);
watch(() => props.kind, () => {
  country.value = "";
  level.value = "";
  funding.value = "";
  load();
});

const countries = computed(() => [...new Set(all.value.map((x) => x.country))].sort());
const levels = computed(() => [...new Set(all.value.flatMap((x) => x.levels))].sort());
const fundings = computed(() => [...new Set(all.value.map((x) => x.funding_type))].sort());
const filtered = computed(() =>
  all.value.filter((row) =>
    matchesOpportunity(row, props.q, country.value, level.value, funding.value),
  ),
);
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">RƏSMİ MƏNBƏLƏR</span>
        <h2>{{ title }}</h2>
      </div>
      <span class="count-pill">{{ filtered.length }} nəticə</span>
    </div>

    <div class="filters">
      <select v-model="country">
        <option value="">Bütün ölkələr</option>
        <option v-for="c in countries" :key="c" :value="c">{{ c }}</option>
      </select>
      <select v-model="level">
        <option value="">Bütün səviyyələr</option>
        <option v-for="l in levels" :key="l" :value="l">{{ l }}</option>
      </select>
      <select v-model="funding">
        <option value="">Bütün maliyyə növləri</option>
        <option v-for="f in fundings" :key="f" :value="f">{{ fundingLabel(f) }}</option>
      </select>
    </div>

    <p v-if="loading" class="state">Yüklənir…</p>
    <p v-else-if="error" class="state error">{{ error }}</p>
    <p v-else-if="!filtered.length" class="state">Filtrə uyğun nəticə yoxdur.</p>
    <div v-else class="cards">
      <OpportunityCard
        v-for="row in filtered"
        :key="row.id"
        :item="row"
        :starred="starredIds.has(row.id)"
        @toggle-star="emit('toggle-star', $event)"
      />
    </div>
  </section>
</template>
