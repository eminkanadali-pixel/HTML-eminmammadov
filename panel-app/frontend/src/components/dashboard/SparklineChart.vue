<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{ values: number[]; labels?: string[]; height?: number; label?: string }>(),
  { height: 56 },
);

const width = 260;
const points = computed(() => {
  const values = props.values.length ? props.values : [0];
  const max = Math.max(1, ...values);
  const step = values.length > 1 ? width / (values.length - 1) : width;
  return values.map((value, index) => {
    const x = values.length > 1 ? index * step : width / 2;
    const y = props.height - 6 - (value / max) * (props.height - 12);
    return { x, y, value };
  });
});
const polyline = computed(() => points.value.map((p) => `${p.x},${p.y}`).join(" "));
const area = computed(
  () =>
    `${points.value[0]?.x ?? 0},${props.height} ${polyline.value} ${points.value[points.value.length - 1]?.x ?? width},${props.height}`,
);
</script>

<template>
  <svg
    class="sparkline"
    :viewBox="`0 0 ${width} ${height}`"
    preserveAspectRatio="none"
    role="img"
    :aria-label="label || 'Sparkline qrafiki'"
  >
    <polygon :points="area" class="spark-area" />
    <polyline :points="polyline" class="spark-line" />
    <circle
      v-for="(point, index) in points"
      :key="index"
      :cx="point.x"
      :cy="point.y"
      r="2.6"
      class="spark-dot"
    >
      <title>{{ labels?.[index] ? labels[index] + ": " : "" }}{{ point.value }}</title>
    </circle>
  </svg>
</template>
