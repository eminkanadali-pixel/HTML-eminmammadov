<script setup lang="ts">
import { ref, watch } from "vue";
import {
  configureSync,
  disconnectSync,
  getSyncConfig,
  syncNow,
  syncState,
} from "@/composables/useSync";

const props = defineProps<{ open: boolean }>();
const emit = defineEmits<{ (e: "close"): void }>();

const token = ref("");
const gistId = ref("");
const busy = ref(false);
const message = ref("");
const error = ref("");

watch(
  () => props.open,
  (open) => {
    if (!open) return;
    const cfg = getSyncConfig();
    token.value = cfg?.token || "";
    gistId.value = cfg?.gistId || "";
    message.value = "";
    error.value = "";
  },
);

async function connect() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  message.value = "";
  try {
    await configureSync(token.value, gistId.value);
    const cfg = getSyncConfig();
    gistId.value = cfg?.gistId || gistId.value;
    message.value = "Sinxronizasiya qoşuldu və vəziyyət yeniləndi.";
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Bağlantı alınmadı";
  } finally {
    busy.value = false;
  }
}

async function pullNow() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  message.value = "";
  try {
    await syncNow();
    message.value = "Sinxronizasiya tamamlandı.";
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Sinxronizasiya alınmadı";
  } finally {
    busy.value = false;
  }
}

function disconnect() {
  disconnectSync();
  token.value = "";
  gistId.value = "";
  error.value = "";
  message.value = "Sinxronizasiya söndürüldü (token bu cihazdan silindi).";
}
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="emit('close')">
    <div class="modal sync-modal" role="dialog" aria-modal="true" aria-label="Sinxronizasiya">
      <button class="modal-close" aria-label="Bağla" @click="emit('close')">×</button>
      <span class="eyebrow">Cihazlar arası</span>
      <h2>Sinxronizasiya</h2>
      <p class="sync-lead">
        Ulduzlar, oxunmuşlar və müraciət statusları telefon, brauzer və masaüstü proqram arasında
        eyni olsun. Vəziyyət sizin şəxsi (gizli) GitHub Gist faylınızda saxlanılır.
      </p>

      <div class="sync-status-row">
        <span class="sync-badge" :class="{ on: syncState.configured }">
          {{ syncState.configured ? "Qoşulub" : "Qoşulmayıb" }}
        </span>
        <span v-if="syncState.syncing" class="note">Sinxronlaşdırılır…</span>
        <span v-else-if="syncState.lastSync" class="note"
          >Son sinxron: {{ syncState.lastSync }}</span
        >
      </div>

      <label class="sync-field">
        <span>GitHub token</span>
        <input
          v-model="token"
          type="password"
          class="login-input"
          placeholder="ghp_… və ya github_pat_…"
          autocomplete="off"
          spellcheck="false"
        />
      </label>

      <label class="sync-field">
        <span>Gist ID <small>(boş buraxsan, avtomatik yeni gizli gist yaradılır)</small></span>
        <input
          v-model="gistId"
          type="text"
          class="login-input"
          placeholder="məs. 1a2b3c4d5e6f…"
          autocomplete="off"
          spellcheck="false"
        />
      </label>

      <div class="sync-help">
        <p>
          1. GitHub-da
          <a
            href="https://github.com/settings/tokens/new?scopes=gist&description=Sexsi-Komekci-sync"
            target="_blank"
            rel="noopener noreferrer"
            >yalnız <b>gist</b> scope ilə token</a
          >
          yarat (Classic token).
        </p>
        <p>2. Tokeni buraya yaz və “Qoşul” düyməsini bas — Gist ID avtomatik yaranacaq.</p>
        <p>3. Digər cihazda eyni token + yaranan Gist ID-ni daxil et.</p>
        <p class="note">
          Token yalnız bu cihazın yaddaşında saxlanılır; “Ayır” düyməsi onu silir. Gist faylı
          gizlidir (ictimai saytdan görünmür).
        </p>
      </div>

      <p v-if="error" class="login-error" role="alert">{{ error }}</p>
      <p v-if="message" class="banner info" role="status">{{ message }}</p>

      <div class="modal-actions sync-actions">
        <button class="btn-primary" :disabled="busy || !token.trim()" @click="connect">
          {{
            busy
              ? "Sinxronlaşdırılır…"
              : syncState.configured
                ? "Yadda saxla və sinxronla"
                : "Qoşul"
          }}
        </button>
        <button v-if="syncState.configured" class="btn-secondary" :disabled="busy" @click="pullNow">
          İndi sinxronla
        </button>
        <button
          v-if="syncState.configured"
          class="btn-secondary"
          :disabled="busy"
          @click="disconnect"
        >
          Ayır
        </button>
      </div>
    </div>
  </div>
</template>
