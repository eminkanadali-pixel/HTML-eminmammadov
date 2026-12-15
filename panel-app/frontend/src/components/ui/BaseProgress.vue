<script setup lang="ts">
withDefaults(
  defineProps<{
    value: number;
    max?: number;
    label?: string;
    tone?: "accent" | "success" | "warn" | "danger";
  }>(),
  { max: 100, tone: "accent" },
);
</script>

<template>
  <div
    class="ui-progress"
    :class="`ui-progress-${tone}`"
    role="progressbar"
    :aria-valuenow="Math.round(value)"
    aria-valuemin="0"
    :aria-valuemax="max"
    :aria-label="label || 'Proqres'"
  >
    <span
      class="ui-progress-bar"
      :style="{ width: Math.max(0, Math.min(100, (value / max) * 100)) + '%' }"
    />
  </div>
</template>
