<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { PaletteCommand } from "@/types";
import { getItems } from "@/api/client";
import AppIcon from "@/components/AppIcon.vue";

const props = defineProps<{ open: boolean; commands: PaletteCommand[] }>();
const emit = defineEmits<{
  (e: "close"): void;
  (e: "run", command: PaletteCommand): void;
  (e: "search", query: string): void;
}>();

const q = ref("");
const index = ref(0);
const input = ref<HTMLInputElement | null>(null);
const itemResults = ref<{ uid: string; title: string; company?: string }[]>([]);
const searching = ref(false);
let timer: ReturnType<typeof setTimeout> | null = null;
let seq = 0;

const commandResults = computed(() => {
  const needle = q.value.trim().toLowerCase();
  return needle
    ? props.commands.filter((command) => command.label.toLowerCase().includes(needle))
    : props.commands;
});

const entries = computed<PaletteCommand[]>(() => {
  const list = [...commandResults.value];
  for (const item of itemResults.value) {
    list.push({
      label: `Elan: ${item.title}${item.company ? " — " + item.company : ""}`,
      action: () => emit("search", q.value.trim()),
    });
  }
  return list;
});

function scheduleItemSearch(term: string) {
  if (timer) clearTimeout(timer);
  const needle = term.trim();
  if (needle.length < 2) {
    itemResults.value = [];
    searching.value = false;
    return;
  }
  timer = setTimeout(async () => {
    const current = ++seq;
    searching.value = true;
    try {
      const rows = await getItems("all", needle, { limit: 5 });
      if (current === seq) {
        itemResults.value = rows.slice(0, 5).map((item) => ({
          uid: item.uid,
          title: item.title,
          company: item.company || item.source,
        }));
      }
    } catch {
      if (current === seq) itemResults.value = [];
    } finally {
      if (current === seq) searching.value = false;
    }
  }, 220);
}

watch(q, (value) => {
  index.value = 0;
  scheduleItemSearch(value);
});

watch(
  () => props.open,
  async (open) => {
    if (!open) return;
    q.value = "";
    index.value = 0;
    itemResults.value = [];
    await nextTick();
    input.value?.focus();
  },
);

watch(
  () => entries.value.length,
  () => {
    index.value = 0;
  },
);

function onKeydown(event: KeyboardEvent) {
  if (event.key === "Escape") {
    event.preventDefault();
    emit("close");
    return;
  }
  if (event.key === "ArrowDown") {
    event.preventDefault();
    index.value = Math.min(index.value + 1, entries.value.length - 1);
    return;
  }
  if (event.key === "ArrowUp") {
    event.preventDefault();
    index.value = Math.max(index.value - 1, 0);
    return;
  }
  if (event.key === "Enter") {
    event.preventDefault();
    const command = entries.value[index.value];
    if (command) emit("run", command);
  }
}
</script>

<template>
  <div v-if="open" class="palette-backdrop" @click.self="emit('close')">
    <div class="palette-box" role="dialog" aria-modal="true" aria-label="Komanda paleti">
      <div class="palette-input-wrap">
        <AppIcon name="search" :size="16" />
        <input
          ref="input"
          v-model="q"
          class="palette-input"
          placeholder="Səhifə, əmr və ya elan axtar…"
          aria-label="Əmr axtarışı"
          @keydown="onKeydown"
        />
        <span v-if="searching" class="palette-spinner" aria-hidden="true" />
      </div>
      <div class="palette-list">
        <button
          v-for="(command, i) in entries"
          :key="command.label + i"
          class="palette-item"
          :class="{ on: i === index }"
          @mouseenter="index = i"
          @click="emit('run', command)"
        >
          {{ command.label }}
        </button>
        <p v-if="q.trim() && !entries.length" class="note">Nəticə tapılmadı.</p>
      </div>
      <div class="palette-hint"><span>↑↓ seç</span><span>Enter aç</span><span>Esc bağla</span></div>
    </div>
  </div>
</template>
