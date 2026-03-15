<template>
  <section class="grid gap-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-2">
        <p class="text-sm font-medium uppercase tracking-[0.22em] text-[#c10073]">AspazJ</p>
        <h1 class="text-3xl font-semibold tracking-tight text-slate-950">Корзина</h1>
      </div>
      <RouterLink
        to="/"
        class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-5 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950"
      >
        Продолжить покупки
      </RouterLink>
    </div>

    <Loader
      v-if="isLoadingProducts"
      label="Загружаю товары из корзины..."
    />

    <EmptyState
      v-else-if="!cartProducts.length"
      title="Корзина пока пустая"
      description="Добавьте товары из каталога, чтобы оформить заказ."
      action-label="Открыть каталог"
      action-to="/"
    />

    <div v-else class="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px] xl:items-start">
      <div class="grid gap-4">
        <CartItem
          v-for="item in cartProducts"
          :key="item.product.id"
          :product="item.product"
          :quantity="item.quantity"
          @update:quantity="cartStore.updateQuantity(item.product.id, $event)"
          @remove="cartStore.removeItem(item.product.id)"
        />
      </div>

      <OrderSummary
        title="Сводка заказа"
        :items="cartProducts"
        :total-amount="totalAmount"
      >
        <RouterLink
          to="/checkout"
          class="inline-flex w-full items-center justify-center rounded-2xl bg-[#c10073] px-5 py-3 text-sm font-semibold text-white shadow-[0_18px_34px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060]"
        >
          Перейти к оформлению
        </RouterLink>
      </OrderSummary>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import CartItem from "../components/CartItem.vue";
import EmptyState from "../components/EmptyState.vue";
import Loader from "../components/Loader.vue";
import OrderSummary from "../components/OrderSummary.vue";
import { useCartStore } from "../stores/cart";
import { useCatalogStore } from "../stores/catalog";

const cartStore = useCartStore();
const catalogStore = useCatalogStore();
const isLoadingProducts = ref(false);

const cartProducts = computed(() => {
  return cartStore.items
    .map((item) => {
      const product = catalogStore.productsMap.get(item.productId);
      return product ? { product, quantity: item.quantity } : null;
    })
    .filter(Boolean);
});

const totalAmount = computed(() => {
  return cartProducts.value.reduce((sum, item) => {
    return sum + Number(item.product.price) * item.quantity;
  }, 0);
});

onMounted(async () => {
  if (cartStore.items.length) {
    isLoadingProducts.value = true;
    await catalogStore.ensureProducts(cartStore.items.map((item) => item.productId));
    isLoadingProducts.value = false;
  }
});
</script>
