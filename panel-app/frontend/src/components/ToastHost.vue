<script setup lang="ts">
import { toastState, runToastAction } from "@/composables/useToast";
import AppIcon from "@/components/AppIcon.vue";

function iconFor(type: string): string {
  if (type === "success") return "check";
  if (type === "error") return "x";
  return "sparkles";
}
</script>

<template>
  <div class="toast-host" aria-live="polite" aria-atomic="false">
    <TransitionGroup name="toast">
      <div
        v-for="item in toastState.items"
        :key="item.id"
        class="toast-item"
        :class="'toast-' + item.type"
        role="status"
      >
        <span class="toast-ico" aria-hidden="true"
          ><AppIcon :name="iconFor(item.type)" :size="14"
        /></span>
        <span class="toast-msg">{{ item.message }}</span>
        <button
          v-if="item.action"
          class="toast-action"
          type="button"
          @click="runToastAction(item.id)"
        >
          {{ item.action.label }}
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
