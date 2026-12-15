<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ text: string; query?: string }>();

const parts = computed(() => {
  const text = props.text || "";
  const needle = (props.query || "").trim();
  if (!needle) return [{ text, hit: false }];
  const lowerText = text.toLowerCase();
  const lowerNeedle = needle.toLowerCase();
  const out: { text: string; hit: boolean }[] = [];
  let cursor = 0;
  let idx = lowerText.indexOf(lowerNeedle, cursor);
  if (idx < 0) return [{ text, hit: false }];
  while (idx >= 0) {
    if (idx > cursor) out.push({ text: text.slice(cursor, idx), hit: false });
    out.push({ text: text.slice(idx, idx + needle.length), hit: true });
    cursor = idx + needle.length;
    idx = lowerText.indexOf(lowerNeedle, cursor);
  }
  if (cursor < text.length) out.push({ text: text.slice(cursor), hit: false });
  return out;
});
</script>

<template>
  <template v-for="(part, i) in parts" :key="i">
    <mark v-if="part.hit" class="hl">{{ part.text }}</mark>
    <template v-else>{{ part.text }}</template>
  </template>
</template>
