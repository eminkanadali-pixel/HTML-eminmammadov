<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { confirmState, resolveConfirm } from "@/composables/useConfirm";

const confirmBtn = ref<HTMLButtonElement | null>(null);

function onKeydown(event: KeyboardEvent) {
  if (!confirmState.current) return;
  if (event.key === "Escape") {
    event.preventDefault();
    resolveConfirm(false);
  }
}

onMounted(() => {
  window.addEventListener("keydown", onKeydown);
});
onUnmounted(() => window.removeEventListener("keydown", onKeydown));
</script>

<template>
  <div v-if="confirmState.current" class="modal-backdrop" @click.self="resolveConfirm(false)">
    <div
      class="modal confirm-modal"
      role="alertdialog"
      aria-modal="true"
      :aria-label="confirmState.current.title"
    >
      <h2>{{ confirmState.current.title }}</h2>
      <p v-if="confirmState.current.message" class="sync-lead">
        {{ confirmState.current.message }}
      </p>
      <div class="modal-actions sync-actions">
        <button class="btn-secondary" type="button" @click="resolveConfirm(false)">Ləğv et</button>
        <button
          ref="confirmBtn"
          class="btn-primary"
          :class="{ danger: confirmState.current.danger }"
          type="button"
          @click="resolveConfirm(true)"
        >
          {{ confirmState.current.confirmLabel }}
        </button>
      </div>
    </div>
  </div>
</template>
