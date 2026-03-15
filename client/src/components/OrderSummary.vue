<template>
  <aside class="sticky top-28 grid gap-5 rounded-[30px] border border-slate-200 bg-white p-6 shadow-[0_28px_70px_-38px_rgba(15,23,42,0.2)]">
    <h2 class="text-xl font-semibold tracking-tight text-slate-950">{{ title }}</h2>
    <div v-if="items.length" class="grid gap-3">
      <div v-for="item in items" :key="item.product.id" class="flex items-start justify-between gap-4 text-sm">
        <span class="max-w-[16rem] text-slate-600">{{ item.product.title }} x {{ item.quantity }}</span>
        <strong class="shrink-0 text-slate-950">{{ formatPrice(item.product.price * item.quantity) }}</strong>
      </div>
    </div>
    <p v-else class="text-sm text-slate-500">Корзина пуста.</p>
    <div class="flex items-center justify-between border-t border-slate-200 pt-5">
      <span class="text-sm font-medium text-slate-600">Итого</span>
      <strong class="text-2xl font-semibold tracking-tight text-slate-950">{{ formatPrice(totalAmount) }}</strong>
    </div>
    <slot />
  </aside>
</template>

<script setup>
import { useCurrency } from "../composables/useCurrency";

defineProps({
  title: {
    type: String,
    default: "Ваш заказ",
  },
  items: {
    type: Array,
    default: () => [],
  },
  totalAmount: {
    type: Number,
    default: 0,
  },
});

const { formatPrice } = useCurrency();
</script>
