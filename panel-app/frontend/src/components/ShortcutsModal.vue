<script setup lang="ts">
import BaseModal from "@/components/ui/BaseModal.vue";

defineProps<{ open: boolean }>();
const emit = defineEmits<{ (e: "close"): void }>();

const shortcuts = [
  { keys: ["Ctrl", "K"], label: "Komanda paletini aç" },
  { keys: ["/"], label: "Axtarış sahəsinə fokus" },
  { keys: ["J"], label: "Siyahıda aşağı hərəkət et" },
  { keys: ["K"], label: "Siyahıda yuxarı hərəkət et" },
  { keys: ["S"], label: "Seçilmiş elanı ulduzla" },
  { keys: ["R"], label: "Seçilmiş elanı oxunmuş kimi işarələ" },
  { keys: ["E"], label: "Seçilmiş elanı arxivlə" },
  { keys: ["Esc"], label: "Açıq pəncərəni / axtarışı bağla" },
  { keys: ["?"], label: "Bu qısayollar siyahısı" },
];
</script>

<template>
  <BaseModal
    :open="open"
    title="Klaviatura qısayolları"
    width="min(520px, 94vw)"
    @close="emit('close')"
  >
    <span class="eyebrow">Sürətli iş</span>
    <h2>Klaviatura qısayolları</h2>
    <p class="sync-lead">Yazı sahələrində yazarkən qısayollar işə düşmür.</p>
    <div class="shortcut-list">
      <div v-for="item in shortcuts" :key="item.label" class="shortcut-row">
        <span class="shortcut-keys">
          <kbd v-for="key in item.keys" :key="key">{{ key }}</kbd>
        </span>
        <span>{{ item.label }}</span>
      </div>
    </div>
  </BaseModal>
</template>
