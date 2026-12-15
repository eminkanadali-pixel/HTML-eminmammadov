<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    segments: { label: string; value: number; color?: string }[];
    size?: number;
    centerLabel?: string;
    centerValue?: string;
    label?: string;
  }>(),
  { size: 132 },
);

const radius = 46;
const circumference = 2 * Math.PI * radius;

const visible = computed(() => props.segments.filter((segment) => segment.value > 0));
const total = computed(() => visible.value.reduce((sum, segment) => sum + segment.value, 0));
const arcs = computed(() => {
  let offset = 0;
  return visible.value.map((segment, index) => {
    const fraction = total.value ? segment.value / total.value : 0;
    const length = fraction * circumference;
    const arc = {
      ...segment,
      dasharray: `${length} ${circumference - length}`,
      dashoffset: -offset,
      color:
        segment.color ||
        ["var(--ac)", "var(--info)", "var(--pink)", "var(--warn)", "var(--ok)", "var(--bad)"][
          index % 6
        ],
    };
    offset += length;
    return arc;
  });
});
</script>

<template>
  <div class="donut-wrap">
    <svg
      class="donut"
      viewBox="0 0 120 120"
      :width="size"
      :height="size"
      role="img"
      :aria-label="label || 'Donut qrafiki'"
    >
      <circle cx="60" cy="60" :r="radius" class="donut-track" />
      <circle
        v-for="arc in arcs"
        :key="arc.label"
        cx="60"
        cy="60"
        :r="radius"
        class="donut-seg"
        :stroke="arc.color"
        :stroke-dasharray="arc.dasharray"
        :stroke-dashoffset="arc.dashoffset"
        transform="rotate(-90 60 60)"
      >
        <title>{{ arc.label }}: {{ arc.value }}</title>
      </circle>
      <text x="60" y="57" text-anchor="middle" class="donut-val">{{ centerValue ?? total }}</text>
      <text x="60" y="72" text-anchor="middle" class="donut-lbl">{{ centerLabel || "" }}</text>
    </svg>
    <ul v-if="segments.length" class="donut-legend">
      <li v-for="arc in arcs" :key="arc.label">
        <i :style="{ background: arc.color }" />
        <span>{{ arc.label }}</span>
        <b>{{ arc.value }}</b>
      </li>
    </ul>
  </div>
</template>
