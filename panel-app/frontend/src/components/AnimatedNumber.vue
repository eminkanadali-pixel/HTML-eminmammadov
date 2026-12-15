<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = withDefaults(defineProps<{ value: number; duration?: number }>(), {
  duration: 700,
});

const shown = ref(0);
let frame = 0;

function animate(from: number, to: number) {
  cancelAnimationFrame(frame);
  const reduced =
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (reduced) {
    shown.value = to;
    return;
  }
  const start = performance.now();
  const duration = Math.max(120, props.duration);
  const step = (now: number) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    shown.value = Math.round(from + (to - from) * eased);
    if (t < 1) frame = requestAnimationFrame(step);
  };
  frame = requestAnimationFrame(step);
}

onMounted(() => animate(0, Number(props.value) || 0));
watch(
  () => props.value,
  (value, old) => animate(Number(old) || shown.value, Number(value) || 0),
);
onBeforeUnmount(() => cancelAnimationFrame(frame));
</script>

<template>
  <span class="animated-number">{{ shown.toLocaleString("az-AZ") }}</span>
</template>
