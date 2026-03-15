import { computed, ref, watch } from "vue";
import { defineStore } from "pinia";

const STORAGE_KEY = "catalog-cart";

function readInitialState() {
  try {
    const rawValue = localStorage.getItem(STORAGE_KEY);
    return rawValue ? JSON.parse(rawValue) : [];
  } catch {
    return [];
  }
}

export const useCartStore = defineStore("cart", () => {
  const items = ref(readInitialState());

  const totalItems = computed(() => {
    return items.value.reduce((sum, item) => sum + item.quantity, 0);
  });

  watch(
    items,
    (nextItems) => {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(nextItems));
    },
    { deep: true },
  );

  function addItem(productId, quantity = 1) {
    const existing = items.value.find((item) => item.productId === productId);

    if (existing) {
      existing.quantity += quantity;
      return;
    }

    items.value.push({ productId, quantity });
  }

  function updateQuantity(productId, quantity) {
    const existing = items.value.find((item) => item.productId === productId);
    if (!existing) {
      return;
    }

    if (quantity <= 0) {
      removeItem(productId);
      return;
    }

    existing.quantity = quantity;
  }

  function removeItem(productId) {
    items.value = items.value.filter((item) => item.productId !== productId);
  }

  function clearCart() {
    items.value = [];
  }

  function hasProduct(productId) {
    return items.value.some((item) => item.productId === productId);
  }

  return {
    items,
    totalItems,
    addItem,
    updateQuantity,
    removeItem,
    clearCart,
    hasProduct,
  };
});
