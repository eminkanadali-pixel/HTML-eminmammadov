<script setup lang="ts">
import { ref, watch } from "vue";
import {
  getNotificationSettings,
  getProfile,
  saveNotificationSettings,
  saveProfile,
  type Profile,
} from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";

const props = defineProps<{ open: boolean }>();
const emit = defineEmits<{ (e: "close"): void; (e: "saved"): void }>();

const fullName = ref("");
const headline = ref("");
const skillsText = ref("");
const experience = ref(0);
const languagesText = ref("");
const remotePref = ref<Profile["remote_pref"]>("");
const location = ref("");
const minSalary = ref(0);
const keywordsText = ref("");
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const message = ref("");

function fill(profile: Profile) {
  fullName.value = profile.full_name || "";
  headline.value = profile.headline || "";
  skillsText.value = (profile.skills || []).join(", ");
  experience.value = profile.experience_years || 0;
  languagesText.value = (profile.languages || []).join(", ");
  remotePref.value = profile.remote_pref || "";
  location.value = profile.location || "";
  minSalary.value = profile.min_salary || 0;
}

function splitList(value: string): string[] {
  return value
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean);
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const [data, settings] = await Promise.all([
      getProfile(),
      getNotificationSettings().catch(() => ({ keywords: [] })),
    ]);
    fill(data.profile);
    keywordsText.value = (settings.keywords || []).join(", ");
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Profil yüklənmədi";
  } finally {
    loading.value = false;
  }
}

async function save() {
  if (saving.value) return;
  saving.value = true;
  error.value = "";
  message.value = "";
  try {
    const [saved] = await Promise.all([
      saveProfile({
        full_name: fullName.value.trim(),
        headline: headline.value.trim(),
        skills: splitList(skillsText.value),
        experience_years: Number(experience.value) || 0,
        languages: splitList(languagesText.value),
        remote_pref: remotePref.value,
        location: location.value.trim(),
        min_salary: Number(minSalary.value) || 0,
      }),
      saveNotificationSettings(splitList(keywordsText.value)).catch(() => null),
    ]);
    fill(saved.profile);
    message.value = "Profil və bildiriş açar sözləri yadda saxlanıldı.";
    emit("saved");
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Yadda saxlanmadı";
  } finally {
    saving.value = false;
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      message.value = "";
      error.value = "";
      void load();
    }
  },
);
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="emit('close')">
    <div class="modal profile-modal" role="dialog" aria-modal="true" aria-label="CV profili">
      <button class="modal-close" aria-label="Bağla" @click="emit('close')">×</button>
      <span class="eyebrow"><AppIcon name="user" :size="13" /> Fərdi profil</span>
      <h2>CV profili və uyğunluq</h2>
      <p class="sync-lead">
        Bacarıqlarınızı yazın — hər vakansiya üçün 0–100 uyğunluq balı hesablanır, ən uyğun elanlar
        isə ana səhifədə göstərilir. Məlumat yalnız bu cihazın bazasında saxlanılır.
      </p>

      <p v-if="loading" class="note">Yüklənir…</p>
      <div v-else class="profile-grid">
        <label class="sync-field">
          <span>Ad, soyad</span>
          <input
            v-model="fullName"
            class="login-input"
            maxlength="120"
            placeholder="Məs. Emin Məmmədov"
          />
        </label>
        <label class="sync-field">
          <span>Vəzifə / ixtisas</span>
          <input
            v-model="headline"
            class="login-input"
            maxlength="160"
            placeholder="Backend Developer"
          />
        </label>
        <label class="sync-field profile-wide">
          <span>Bacarıqlar <small>(vergüllə: python, fastapi, sql, excel)</small></span>
          <input v-model="skillsText" class="login-input" placeholder="python, fastapi, sql" />
        </label>
        <label class="sync-field">
          <span>İş təcrübəsi (il)</span>
          <input v-model.number="experience" class="login-input" type="number" min="0" max="60" />
        </label>
        <label class="sync-field">
          <span>Dillər</span>
          <input v-model="languagesText" class="login-input" placeholder="AZ, EN, RU" />
        </label>
        <label class="sync-field">
          <span>İş rejimi üstünlüyü</span>
          <select v-model="remotePref" class="login-input">
            <option value="">Fərq etməz</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hibrid</option>
            <option value="ofis">Ofis</option>
          </select>
        </label>
        <label class="sync-field">
          <span>Şəhər / lokasiya</span>
          <input v-model="location" class="login-input" placeholder="Bakı" />
        </label>
        <label class="sync-field">
          <span>Minimum maaş gözləntisi (AZN)</span>
          <input v-model.number="minSalary" class="login-input" type="number" min="0" />
        </label>
      </div>

      <div class="profile-extra">
        <h3><AppIcon name="note" :size="15" /> Telegram bildiriş açar sözləri</h3>
        <p class="note">
          Yalnız bu sözlərə uyğun yeni elanlar göndərilir (vergüllə ayırın). Lokal tətbiqin bildiriş
          skriptləri üçün nəzərdə tutulub.
        </p>
        <input
          v-model="keywordsText"
          class="login-input"
          placeholder="python, remote, scholarship, təqaüd"
        />
      </div>

      <p v-if="error" class="login-error" role="alert">{{ error }}</p>
      <p v-if="message" class="banner info" role="status">{{ message }}</p>

      <div class="modal-actions sync-actions">
        <button class="btn-primary" :disabled="saving || loading" @click="save">
          <AppIcon name="check" :size="15" /> {{ saving ? "Saxlanılır…" : "Yadda saxla" }}
        </button>
        <button class="btn-secondary" @click="emit('close')">Bağla</button>
      </div>
    </div>
  </div>
</template>
