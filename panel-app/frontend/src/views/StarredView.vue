<script setup lang="ts">
import ItemCard from "@/components/ItemCard.vue";
import OpportunityCard from "@/components/OpportunityCard.vue";
import type { Item, Opportunity } from "@/types";

const props = defineProps<{
  items: Array<Item | Opportunity>;
  starredIds: Set<string>;
  statuses: Record<string, string>;
  readIds: Set<string>;
}>();
const emit = defineEmits<{
  (e: "toggle-star", item: Item | Opportunity): void;
  (e: "cycle-status", item: Item): void;
  (e: "mark-read", item: Item): void;
}>();

function isOpportunity(item: Item | Opportunity): item is Opportunity {
  return "official_url" in item;
}
function asItem(item: Item | Opportunity): Item {
  return item as Item;
}
function keyOf(item: Item | Opportunity): string {
  return isOpportunity(item) ? item.id : item.uid;
}
</script>

<template>
  <section>
    <div class="section-head">
      <div>
        <span class="eyebrow">ŞƏXSİ SEÇİMLƏR</span>
        <h2>Ulduzlar</h2>
      </div>
      <span class="count-pill">{{ props.items.length }} nəticə</span>
    </div>

    <p v-if="!props.items.length" class="state">
      Hələ ulduzlanmış element yoxdur. Kartlardaki ☆ düyməsi ilə əlavə edin.
    </p>
    <div v-else class="cards">
      <template v-for="item in props.items" :key="keyOf(item)">
        <OpportunityCard
          v-if="isOpportunity(item)"
          :item="item"
          :starred="starredIds.has(item.id)"
          @toggle-star="emit('toggle-star', $event)"
        />
        <ItemCard
          v-else
          :item="asItem(item)"
          :starred="starredIds.has(keyOf(item))"
          :status="statuses[asItem(item).uid] || asItem(item).status || ''"
          :read="readIds.has(asItem(item).uid)"
          @toggle-star="emit('toggle-star', $event)"
          @cycle-status="emit('cycle-status', $event)"
          @mark-read="emit('mark-read', $event)"
        />
      </template>
    </div>
  </section>
</template>
