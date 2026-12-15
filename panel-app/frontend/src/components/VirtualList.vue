<script setup lang="ts" generic="T">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";

const props = withDefaults(
  defineProps<{
    items: T[];
    itemHeight?: number;
    maxHeight?: number;
    buffer?: number;
    ariaLabel?: string;
  }>(),
  { itemHeight: 64, maxHeight: 680, buffer: 6 },
);

const scrollTop = ref(0);
const viewport = ref(props.maxHeight);
const container = ref<HTMLElement | null>(null);
let observer: ResizeObserver | null = null;

const start = computed(() =>
  Math.max(0, Math.floor(scrollTop.value / props.itemHeight) - props.buffer),
);
const end = computed(() =>
  Math.min(
    props.items.length,
    Math.ceil((scrollTop.value + viewport.value) / props.itemHeight) + props.buffer,
  ),
);
const rows = computed(() =>
  props.items.slice(start.value, end.value).map((item, i) => ({ item, index: start.value + i })),
);
const topPad = computed(() => start.value * props.itemHeight);
const totalHeight = computed(() => props.items.length * props.itemHeight);
const boxHeight = computed(() =>
  Math.min(props.maxHeight, Math.max(props.itemHeight, totalHeight.value)),
);

function onScroll(event: Event) {
  scrollTop.value = (event.target as HTMLElement).scrollTop;
}

onMounted(() => {
  if (container.value && typeof ResizeObserver !== "undefined") {
    observer = new ResizeObserver((entries) => {
      const height = entries[0]?.contentRect.height;
      if (height) viewport.value = height;
    });
    observer.observe(container.value);
  }
});
onBeforeUnmount(() => observer?.disconnect());
</script>

<template>
  <div
    ref="container"
    class="virtual-list"
    :style="{ height: boxHeight + 'px' }"
    :aria-label="ariaLabel || 'Siyahı'"
    tabindex="0"
    @scroll="onScroll"
  >
    <div class="virtual-spacer" :style="{ height: totalHeight + 'px' }">
      <div class="virtual-window" :style="{ transform: `translateY(${topPad}px)` }">
        <div
          v-for="row in rows"
          :key="row.index"
          class="virtual-row"
          :style="{ height: itemHeight + 'px' }"
        >
          <slot :item="row.item" :index="row.index" />
        </div>
      </div>
    </div>
  </div>
</template>
