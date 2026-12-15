<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import OpportunityCard from "@/components/OpportunityCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { STATIC_MODE } from "@/api/static";
import SkeletonCards from "@/components/SkeletonCards.vue";
import { getOpportunities } from "@/api/client";
import { matchesOpportunity, fundingLabel } from "@/lib/filter";
import { deadlineInfo, isDeadlineStale } from "@/lib/dates";
import { safeUrl } from "@/lib/url";
import type { Opportunity } from "@/types";

const isStatic = STATIC_MODE;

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
const language = ref("");
const employment = ref("");
const visa = ref("");
const category = ref("");
const verified = ref(false);
const soon = ref(false);
const localQ = ref("");
const selected = ref<Opportunity | null>(null);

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
watch(
  () => props.kind,
  () => {
    country.value = "";
    level.value = "";
    funding.value = "";
    language.value = "";
    employment.value = "";
    visa.value = "";
    category.value = "";
    verified.value = false;
    soon.value = false;
    localQ.value = "";
    load();
  },
);

const countries = computed(() => [...new Set(all.value.map((x) => x.country))].sort());
const levels = computed(() => [...new Set(all.value.flatMap((x) => x.levels))].sort());
const fundings = computed(() => [...new Set(all.value.map((x) => x.funding_type))].sort());
const languages = computed(() =>
  [...new Set(all.value.map((x) => x.language).filter(Boolean))].sort(),
);
const employments = computed(() =>
  [...new Set(all.value.map((x) => x.employment_type).filter(Boolean))].sort(),
);
const visas = computed(() =>
  [...new Set(all.value.map((x) => x.visa_sponsorship).filter(Boolean))].sort(),
);
const categories = computed(() =>
  [...new Set(all.value.map((x) => x.category).filter(Boolean))].sort(),
);
const effectiveQ = computed(() => localQ.value.trim() || props.q);
const filtered = computed(() =>
  all.value.filter((row) =>
    matchesOpportunity(
      row,
      effectiveQ.value,
      country.value,
      level.value,
      funding.value,
      language.value,
      employment.value,
      visa.value,
      category.value,
      verified.value,
      soon.value ? 7 : 0,
    ),
  ),
);

function resetFilters() {
  country.value = "";
  level.value = "";
  funding.value = "";
  language.value = "";
  employment.value = "";
  visa.value = "";
  category.value = "";
  verified.value = false;
  soon.value = false;
  localQ.value = "";
}

function deadlineText(item: Opportunity): string {
  const info = deadlineInfo(item.deadline);
  if (info.kind === "none") return "—";
  if (info.kind === "invalid") return info.label;
  return `${item.deadline} (${info.label})`;
}
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">RƏSMİ MƏNBƏLƏR</span>
        <h2>{{ title }}</h2>
      </div>
      <span class="count-pill">{{ filtered.length }} / {{ all.length }} nəticə</span>
    </div>

    <div class="filters">
      <input
        v-model="localQ"
        class="opp-search"
        type="search"
        placeholder="Axtar: proqram, ölkə, sahə…"
        aria-label="Opportunity axtarışı"
      />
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
      <select v-model="language">
        <option value="">Bütün dillər</option>
        <option v-for="l in languages" :key="l" :value="l">{{ l }}</option>
      </select>
      <select v-if="kind === 'job'" v-model="employment">
        <option value="">Bütün iş növləri</option>
        <option v-for="e in employments" :key="e" :value="e">{{ e }}</option>
      </select>
      <select v-if="kind === 'job'" v-model="visa">
        <option value="">Viza: hamısı</option>
        <option v-for="v in visas" :key="v" :value="v">{{ v }}</option>
      </select>
      <select v-model="category">
        <option value="">Bütün kateqoriyalar</option>
        <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
      </select>
      <label class="toggle">
        <input v-model="verified" type="checkbox" />
        Yalnız təsdiqli
      </label>
      <label class="toggle">
        <input v-model="soon" type="checkbox" />
        7 gündə bitən
      </label>
      <a v-if="!isStatic" class="secondary ics-link" href="/api/calendar.ics" download>
        <AppIcon name="calendar" :size="14" /> Təqvim (.ics)
      </a>
      <button class="secondary reset" @click="resetFilters">Sıfırla</button>
    </div>

    <SkeletonCards v-if="loading" :count="4" />
    <div v-else-if="error" class="state error">
      <p>{{ error }}</p>
      <button class="secondary" type="button" @click="load">Yenidən cəhd et</button>
    </div>
    <p v-else-if="!filtered.length" class="state">Filtrə uyğun nəticə yoxdur.</p>
    <div v-else class="cards">
      <OpportunityCard
        v-for="row in filtered"
        :key="row.id"
        :item="row"
        :starred="starredIds.has(row.id)"
        @toggle-star="emit('toggle-star', $event)"
        @open="selected = $event"
      />
    </div>

    <div v-if="selected" class="modal-backdrop" @click.self="selected = null">
      <article class="modal">
        <button class="modal-close" @click="selected = null">✕</button>
        <span class="eyebrow">{{ selected.kind === "job" ? "XARİCDƏ İŞ" : "XARİCDƏ TƏHSİL" }}</span>
        <h2>{{ selected.title }}</h2>
        <p class="org">
          {{ selected.organization }} · {{ selected.country }}
          <span v-if="selected.city"> · {{ selected.city }}</span>
        </p>
        <p class="desc">{{ selected.description }}</p>
        <dl class="detail-grid">
          <template v-if="selected.kind === 'job'">
            <dt>İş növü</dt>
            <dd>{{ selected.employment_type || "—" }}</dd>
            <dt>Viza</dt>
            <dd>{{ selected.visa_sponsorship || "—" }}</dd>
            <dt>Maaş</dt>
            <dd>{{ selected.salary || "—" }}</dd>
          </template>
          <template v-else>
            <dt>Təhsil haqqı</dt>
            <dd>{{ selected.tuition || "—" }}</dd>
            <dt>Təqaüd</dt>
            <dd>{{ selected.scholarship_type || "—" }}</dd>
            <dt>Səviyyə</dt>
            <dd>{{ selected.level_summary || selected.levels.join(", ") }}</dd>
          </template>
          <dt>Dil</dt>
          <dd>{{ selected.language || "—" }}</dd>
          <dt>Son tarix</dt>
          <dd>{{ deadlineText(selected) }}</dd>
          <template v-if="selected.deadline_note">
            <dt>Tarix qeydi</dt>
            <dd>{{ selected.deadline_note }}</dd>
          </template>
          <template v-if="selected.deadline_checked">
            <dt>Tarix yoxlanıb</dt>
            <dd>
              {{ selected.deadline_checked }}
              <span v-if="isDeadlineStale(selected.deadline_checked)" class="stale-note">
                · yenilənmə lazımdır
              </span>
            </dd>
          </template>
          <dt>Kateqoriya</dt>
          <dd>{{ selected.category || "—" }}</dd>
          <dt>Yoxlanılıb</dt>
          <dd>{{ selected.last_checked }}</dd>
          <dt>Status</dt>
          <dd>{{ selected.status || "active" }}</dd>
        </dl>
        <div class="modal-actions">
          <a
            class="btn-primary"
            :href="safeUrl(selected.official_url)"
            target="_blank"
            rel="noopener noreferrer"
          >
            Rəsmi səhifə ↗
          </a>
          <a
            class="secondary"
            :href="safeUrl(selected.source_url)"
            target="_blank"
            rel="noopener noreferrer"
          >
            Mənbə
          </a>
          <a
            v-if="selected.deadline_url"
            class="secondary"
            :href="safeUrl(selected.deadline_url)"
            target="_blank"
            rel="noopener noreferrer"
          >
            Rəsmi tarixlər ↗
          </a>
          <button class="secondary" @click="emit('toggle-star', selected)">
            {{ starredIds.has(selected.id) ? "★ Ulduzda" : "☆ Saxla" }}
          </button>
        </div>
      </article>
    </div>
  </section>
</template>
