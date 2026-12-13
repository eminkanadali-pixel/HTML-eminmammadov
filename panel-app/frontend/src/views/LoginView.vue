<script setup lang="ts">
import { ref } from "vue";
import { login } from "@/api/client";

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
    const message = cause instanceof Error ? cause.message : "";
    error.value = message.includes("429")
      ? "Çox cəhd edildi. Bir neçə saniyə sonra yenidən yoxlayın."
      : "Parol yanlışdır.";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="login-screen">
    <form class="login-box" @submit.prevent="submit">
      <span class="logo">ŞK</span>
      <h2>Şəxsi Köməkçi 2.0</h2>
      <p class="login-note">Lokal panel — davam etmək üçün parolu daxil edin.</p>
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
      <small class="login-hint">
        Parolu dəyişmək: <code>panel-app\tools\set_password.py</code>
      </small>
    </form>
  </div>
</template>
