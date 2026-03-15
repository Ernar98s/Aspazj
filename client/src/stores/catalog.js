import { computed, ref } from "vue";
import { defineStore } from "pinia";
import { fetchProductById } from "../api/products";

export const useCatalogStore = defineStore("catalog", () => {
  const productsById = ref({});

  const productsMap = computed(() => {
    return new Map(
      Object.values(productsById.value).map((product) => [product.id, product]),
    );
  });

  async function ensureProducts(productIds) {
    const missingIds = productIds.filter((id) => !productsById.value[id]);

    if (!missingIds.length) {
      return;
    }

    const results = await Promise.allSettled(
      missingIds.map((id) => fetchProductById(id)),
    );

    results.forEach((result) => {
      if (result.status === "fulfilled") {
        const product = result.value.data;
        productsById.value[product.id] = product;
      }
    });
  }

  function setProducts(products) {
    products.forEach((product) => {
      productsById.value[product.id] = product;
    });
  }

  return {
    productsMap,
    ensureProducts,
    setProducts,
  };
});
