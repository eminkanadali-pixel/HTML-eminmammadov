<script setup lang="ts">
withDefaults(defineProps<{ count?: number }>(), { count: 6 });
</script>

<template>
  <div class="cards skeleton-grid" aria-hidden="true">
    <div v-for="n in count" :key="n" class="card skeleton-card">
      <div class="sk-row">
        <span class="sk sk-chip"></span>
        <span class="sk sk-date"></span>
      </div>
      <span class="sk sk-line w85"></span>
      <span class="sk sk-line w60"></span>
      <span class="sk sk-line w40"></span>
      <div class="sk-foot">
        <span class="sk sk-btn"></span>
        <span class="sk sk-btn"></span>
      </div>
    </div>
  </div>
</template>
