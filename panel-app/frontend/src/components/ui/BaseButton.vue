<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";

const props = withDefaults(
  defineProps<{
    variant?: "primary" | "secondary" | "ghost" | "danger";
    size?: "sm" | "md" | "lg";
    loading?: boolean;
    disabled?: boolean;
    icon?: string;
    type?: "button" | "submit";
  }>(),
  { variant: "secondary", size: "md", loading: false, disabled: false, type: "button" },
);

const emit = defineEmits<{ (e: "click", event: MouseEvent): void }>();

function onClick(event: MouseEvent) {
  if (props.disabled || props.loading) return;
  emit("click", event);
}
</script>

<template>
  <button
    :type="type"
    class="ui-btn"
    :class="[`ui-btn-${variant}`, `ui-btn-${size}`, { 'is-loading': loading }]"
    :disabled="disabled || loading"
    :aria-busy="loading"
    @click="onClick"
  >
    <AppIcon v-if="icon && !loading" :name="icon" :size="15" />
    <AppIcon v-if="loading" name="refresh" :size="15" class="spin" />
    <slot />
  </button>
</template>
