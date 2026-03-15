<template>
  <article class="group flex h-full flex-col overflow-hidden rounded-[22px] border border-slate-200 bg-white shadow-[0_20px_48px_-32px_rgba(15,23,42,0.18)] transition duration-300 hover:-translate-y-1 hover:shadow-[0_28px_56px_-30px_rgba(193,0,115,0.2)]">
    <RouterLink :to="`/product/${product.id}`" class="block h-44 overflow-hidden bg-slate-100">
      <img
        v-if="product.image"
        :src="product.image"
        :alt="product.title"
        loading="lazy"
        class="h-full w-full object-contain p-3 transition duration-500 group-hover:scale-105"
      />
      <div v-else class="flex h-full items-center justify-center bg-slate-100 text-sm font-medium text-slate-400">Нет фото</div>
    </RouterLink>

    <div class="flex min-h-[132px] flex-1 flex-col gap-3 p-4">
      <RouterLink :to="`/product/${product.id}`" class="line-clamp-2 min-h-[2.5rem] text-sm font-semibold leading-5 text-slate-950 transition group-hover:text-[#c10073]">
        {{ product.title }}
      </RouterLink>
      <div class="mt-auto flex items-center justify-between gap-4">
        <strong class="text-sm font-semibold text-slate-950">{{ formatPrice(product.price) }}</strong>
        <span class="text-xs text-slate-500">Остаток: {{ product.stock }}</span>
      </div>
      <div class="flex gap-2 pt-1">
        <RouterLink
          :to="`/product/${product.id}`"
          class="inline-flex flex-1 items-center justify-center rounded-xl border border-slate-200 px-3 py-2.5 text-xs font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950"
        >
          Подробнее
        </RouterLink>
        <button
          class="inline-flex flex-1 items-center justify-center rounded-xl bg-[#c10073] px-3 py-2.5 text-xs font-semibold text-white shadow-[0_16px_28px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:shadow-none"
          type="button"
          :disabled="product.stock <= 0"
          @click="addToCart"
        >
          В корзину
        </button>
      </div>
    </div>
  </article>
</template>

<script setup>
import { RouterLink } from "vue-router";
import { useCurrency } from "../composables/useCurrency";
import { useCartStore } from "../stores/cart";

const props = defineProps({
  product: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(["added"]);

const cartStore = useCartStore();
const { formatPrice } = useCurrency();

function addToCart() {
  cartStore.addItem(props.product.id, 1);
  emit("added", props.product);
}
</script>
