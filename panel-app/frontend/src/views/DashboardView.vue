<script setup lang="ts">
import type { Counts, Health } from "@/types";

defineProps<{ counts: Counts; health: Health | null }>();
const emit = defineEmits<{ (e: "go", tab: string): void }>();

const cards = [
  ["jobs_az", "İş · AZ", "💼"],
  ["jobs_remote", "Remote iş", "🌍"],
  ["news_az", "Xəbər · AZ", "📰"],
  ["news_tech", "Texno", "💻"],
  ["learning", "Öyrənmə", "🎓"],
  ["places", "Məkanlar", "📍"],
  ["abroad_jobs", "Xaricdə iş", "✈️"],
  ["abroad_education", "Xaricdə təhsil", "🏫"],
] as const;
</script>

<template>
  <section class="dashboard">
    <div class="hero">
      <div>
        <span class="eyebrow">ŞƏXSİ KÖMƏKÇİ 2.0</span>
        <h2>Bütün fürsətlər bir yerdə</h2>
        <p>
          Mövcud panel datası + yeni xaricdə iş və təhsil imkanları.
          Bütün məlumatlar rəsmi mənbələrə keçidlə göstərilir.
        </p>
      </div>
      <div class="health" :class="health?.status">
        <b>{{ health?.status || "yüklənir" }}</b>
        <span>DB: {{ health?.database || "—" }}</span>
        <span>Son data: {{ health?.generated_at || "—" }}</span>
      </div>
    </div>

    <div class="stat-grid">
      <button v-for="[key, label, icon] in cards" :key="key" class="stat" @click="emit('go', key)">
        <span>{{ icon }}</span>
        <b>{{ counts[key]?.total ?? 0 }}</b>
        <small>{{ label }}</small>
      </button>
    </div>

    <div class="panel">
      <h3>Yeni bölmələr</h3>
      <div class="quick-links">
        <button class="btn-primary" @click="emit('go', 'abroad_jobs')">✈️ Xaricdə işlər</button>
        <button class="btn-secondary" @click="emit('go', 'abroad_education')">🏫 Xaricdə təhsil</button>
        <button class="btn-secondary" @click="emit('go', 'starred')">⭐ Ulduzlar</button>
      </div>
      <p class="note">
        Xaricdə iş və təhsil bölmələri hazırda rəsmi portal/proqram kataloqudur.
        Fərdi vakansiyalar yalnız hüquqi icazəli mənbələrdən əlavə olunacaq.
      </p>
    </div>
  </section>
</template>
