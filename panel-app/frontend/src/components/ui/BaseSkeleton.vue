<script setup lang="ts">
withDefaults(
  defineProps<{
    width?: string;
    height?: string;
    radius?: string;
    circle?: boolean;
    lines?: number;
  }>(),
  { width: "100%", height: "14px", radius: "8px", circle: false, lines: 1 },
);
</script>

<template>
  <div v-if="lines > 1" class="ui-skeleton-lines" aria-hidden="true">
    <span
      v-for="n in lines"
      :key="n"
      class="ui-skeleton"
      :style="{ width: n === lines ? '55%' : width, height, borderRadius: radius }"
    />
  </div>
  <span
    v-else
    class="ui-skeleton"
    :class="{ circle }"
    :style="{ width, height, borderRadius: circle ? '50%' : radius }"
    aria-hidden="true"
  />
</template>
