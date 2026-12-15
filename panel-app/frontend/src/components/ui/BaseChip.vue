<script setup lang="ts">
defineProps<{ active?: boolean; removable?: boolean }>();
const emit = defineEmits<{ (e: "remove"): void; (e: "click"): void }>();
</script>

<template>
  <button type="button" class="ui-chip" :class="{ active }" @click="emit('click')">
    <slot />
    <span
      v-if="removable"
      class="ui-chip-x"
      role="button"
      aria-label="Sil"
      tabindex="0"
      @click.stop="emit('remove')"
      @keydown.enter.stop="emit('remove')"
      >×</span
    >
  </button>
</template>
