<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";

const props = withDefaults(
  defineProps<{ open: boolean; title?: string; ariaLabel?: string; width?: string }>(),
  { width: "min(720px, 96vw)" },
);
const emit = defineEmits<{ (e: "close"): void }>();

const box = ref<HTMLElement | null>(null);
let previousFocus: HTMLElement | null = null;

function focusables(): HTMLElement[] {
  if (!box.value) return [];
  return Array.from(
    box.value.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => el.offsetParent !== null);
}

function onKeydown(event: KeyboardEvent) {
  if (!props.open) return;
  if (event.key === "Escape") {
    event.preventDefault();
    event.stopPropagation();
    emit("close");
    return;
  }
  if (event.key === "Tab") {
    const items = focusables();
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement as HTMLElement | null;
    if (event.shiftKey && (active === first || !box.value?.contains(active))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      previousFocus = document.activeElement as HTMLElement | null;
      document.addEventListener("keydown", onKeydown, true);
      await nextTick();
      const items = focusables();
      (items.find((el) => el.classList.contains("modal-close")) || items[0] || box.value)?.focus();
    } else {
      document.removeEventListener("keydown", onKeydown, true);
      previousFocus?.focus?.();
      previousFocus = null;
    }
  },
);

onBeforeUnmount(() => document.removeEventListener("keydown", onKeydown, true));
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click.self="emit('close')">
      <div
        ref="box"
        class="modal base-modal"
        role="dialog"
        aria-modal="true"
        :aria-label="ariaLabel || title || 'Pəncərə'"
        :style="{ width: width }"
        tabindex="-1"
      >
        <button class="modal-close" type="button" aria-label="Bağla" @click="emit('close')">
          <AppIcon name="x" :size="16" />
        </button>
        <slot />
      </div>
    </div>
  </Teleport>
</template>
