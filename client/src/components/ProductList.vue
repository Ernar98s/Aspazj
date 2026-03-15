<template>
  <div class="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-4">
    <ProductCard
      v-for="product in products"
      :key="product.id"
      :product="product"
      @added="$emit('added', $event)"
    />
  </div>
</template>

<script setup>
import ProductCard from "./ProductCard.vue";

defineProps({
  products: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["added"]);
</script>
