<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";

const props = defineProps<{ open: boolean; title?: string; ariaLabel?: string; width?: string }>();
const emit = defineEmits<{ (e: "close"): void }>();

const panel = ref<HTMLElement | null>(null);
let previousFocus: HTMLElement | null = null;

function onKeydown(event: KeyboardEvent) {
  if (!props.open) return;
  if (event.key === "Escape") {
    event.preventDefault();
    emit("close");
    return;
  }
  if (event.key === "Tab" && panel.value) {
    const items = Array.from(
      panel.value.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      ),
    ).filter((el) => el.offsetParent !== null);
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement as HTMLElement | null;
    if (event.shiftKey && active === first) {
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
      panel.value?.focus();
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
    <Transition name="drawer-fade">
      <div v-if="open" class="drawer-backdrop" @click.self="emit('close')">
        <Transition name="drawer-slide" appear>
          <aside
            ref="panel"
            class="drawer-panel"
            role="dialog"
            aria-modal="true"
            :aria-label="ariaLabel || title || 'Panel'"
            :style="{ width: width || 'min(540px, 96vw)' }"
            tabindex="-1"
          >
            <header class="drawer-head">
              <div class="drawer-title">
                <slot name="title">{{ title }}</slot>
              </div>
              <button class="modal-close" type="button" aria-label="Bağla" @click="emit('close')">
                <AppIcon name="x" :size="16" />
              </button>
            </header>
            <div class="drawer-body"><slot /></div>
            <footer v-if="$slots.footer" class="drawer-foot"><slot name="footer" /></footer>
          </aside>
        </Transition>
      </div>
    </Transition>
  </Teleport>
</template>
