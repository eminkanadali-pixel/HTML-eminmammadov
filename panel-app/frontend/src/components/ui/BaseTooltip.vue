<script setup lang="ts">
defineProps<{ text: string; position?: "top" | "bottom" }>();
</script>

<template>
  <span class="ui-tooltip" :data-tip="text" :class="`tip-${position || 'top'}`" tabindex="0">
    <slot />
  </span>
</template>
