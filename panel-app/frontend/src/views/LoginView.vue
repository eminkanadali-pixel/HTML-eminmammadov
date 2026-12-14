<script setup lang="ts">
import { ref } from "vue";
import { ApiError, login } from "@/api/client";
import AppLogo from "@/components/AppLogo.vue";

const emit = defineEmits<{ (e: "done"): void }>();
const password = ref("");
const error = ref("");
const busy = ref(false);

async function submit() {
  if (!password.value || busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await login(password.value);
    password.value = "";
    emit("done");
  } catch (cause) {
    if (cause instanceof ApiError && cause.isRateLimited) {
      error.value = "Çox cəhd edildi. Bir neçə saniyə sonra yenidən yoxlayın.";
    } else if (cause instanceof ApiError && cause.isAuth) {
      error.value = "Parol yanlışdır.";
    } else {
      error.value = "Bağlantı xətası. Yenidən cəhd edin.";
    }
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="login-screen">
    <aside class="login-brand">
      <div class="brand">
        <AppLogo class="logo" />
        <div>
          <b>Şəxsi Köməkçi 2.0</b>
          <small>Karyera &amp; monitorinq</small>
        </div>
      </div>

      <div>
        <h1>Karyeranı bir yerdən idarə et.</h1>
        <p>
          Vakansiyalar, xaricdə iş və təhsil imkanları, xəbərlər — hamısı bir panelde. Məlumatlar
          yalnız sizin cihazınızda və parolla qorunur.
        </p>
      </div>

      <div class="login-points">
        <span>Rəsmi mənbələrə birbaşa keçid</span>
        <span>Ulduz, status və müraciət tarixçəsi</span>
        <span>Lokal · bulud yoxdur · parol qorunur</span>
      </div>
    </aside>

    <div class="login-side">
      <form class="login-box" @submit.prevent="submit">
        <span class="eyebrow">Xoş gəlmisiniz</span>
        <h2>Panelə giriş</h2>
        <p class="login-note">Davam etmək üçün parolu daxil edin.</p>
        <input
          v-model="password"
          type="password"
          class="login-input"
          placeholder="Parol"
          aria-label="Panel parolu"
          autocomplete="current-password"
          autofocus
        />
        <p v-if="error" class="login-error" role="alert">{{ error }}</p>
        <button class="btn-primary login-btn" type="submit" :disabled="busy || !password">
          {{ busy ? "Yoxlanılır…" : "Daxil ol" }}
        </button>
        <small class="login-hint"> Parolu dəyişmək: <code>panel-app\PAROL-TEYIN.bat</code> </small>
      </form>
    </div>
  </div>
</template>
