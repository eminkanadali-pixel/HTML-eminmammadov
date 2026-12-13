<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { PaletteCommand } from "@/types";

const props = defineProps<{ open: boolean; commands: PaletteCommand[] }>();
const emit = defineEmits<{
  (e: "close"): void;
  (e: "run", command: PaletteCommand): void;
}>();

const q = ref("");
const index = ref(0);
const input = ref<HTMLInputElement | null>(null);

const results = computed(() => {
  const needle = q.value.trim().toLowerCase();
  return needle
    ? props.commands.filter((command) => command.label.toLowerCase().includes(needle))
    : props.commands;
});

watch(
  () => props.open,
  async (open) => {
    if (!open) return;
    q.value = "";
    index.value = 0;
    await nextTick();
    input.value?.focus();
  },
);

watch(results, () => {
  index.value = 0;
});

function onKeydown(event: KeyboardEvent) {
  if (event.key === "Escape") {
    event.preventDefault();
    emit("close");
    return;
  }
  if (event.key === "ArrowDown") {
    event.preventDefault();
    index.value = Math.min(index.value + 1, results.value.length - 1);
    return;
  }
  if (event.key === "ArrowUp") {
    event.preventDefault();
    index.value = Math.max(index.value - 1, 0);
    return;
  }
  if (event.key === "Enter") {
    event.preventDefault();
    const command = results.value[index.value];
    if (command) emit("run", command);
  }
}
</script>

<template>
  <div v-if="open" class="palette-backdrop" @click.self="emit('close')">
    <div class="palette-box">
      <input
        ref="input"
        v-model="q"
        class="palette-input"
        placeholder="Əmr və ya bölmə axtar…"
        aria-label="Əmr axtarışı"
        @keydown="onKeydown"
      />
      <button
        v-for="(command, i) in results"
        :key="command.label"
        class="palette-item"
        :class="{ on: i === index }"
        @mouseenter="index = i"
        @click="emit('run', command)"
      >
        {{ command.label }}
      </button>
      <div class="palette-hint"><span>↑↓ seç</span><span>Enter aç</span><span>Esc bağla</span></div>
    </div>
  </div>
</template>
