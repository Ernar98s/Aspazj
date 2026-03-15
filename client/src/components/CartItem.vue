<template>
  <article class="grid gap-5 rounded-[28px] border border-slate-200 bg-white p-5 shadow-[0_24px_60px_-38px_rgba(15,23,42,0.18)] lg:grid-cols-[140px_minmax(0,1fr)_auto]">
    <div class="overflow-hidden rounded-3xl bg-slate-100">
      <img v-if="product.image" :src="product.image" :alt="product.title" class="aspect-square h-full w-full object-cover" />
      <div v-else class="flex aspect-square items-center justify-center text-sm font-medium text-slate-400">Нет фото</div>
    </div>

    <div class="grid content-start gap-3">
      <RouterLink :to="`/product/${product.id}`" class="text-xl font-semibold tracking-tight text-slate-950 transition hover:text-[#c10073]">
        {{ product.title }}
      </RouterLink>
      <p class="text-sm text-slate-500">{{ product.category }}</p>
      <strong class="text-base text-slate-950">{{ formatPrice(product.price) }}</strong>
    </div>

    <div class="grid gap-4 lg:justify-items-end">
      <label class="grid gap-2">
        <span class="text-sm font-medium text-slate-600">Кол-во</span>
        <input
          :value="quantity"
          type="number"
          min="1"
          class="h-11 w-28 rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm text-slate-950 outline-none transition focus:border-[#c10073] focus:bg-white focus:ring-4 focus:ring-[#c10073]/10"
          @input="$emit('update:quantity', Number($event.target.value))"
        />
      </label>
      <strong class="text-base font-semibold text-slate-950">{{ formatPrice(product.price * quantity) }}</strong>
      <button
        class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-4 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950"
        type="button"
        @click="$emit('remove')"
      >
        Удалить
      </button>
    </div>
  </article>
</template>

<script setup>
import { RouterLink } from "vue-router";
import { useCurrency } from "../composables/useCurrency";

defineProps({
  product: {
    type: Object,
    required: true,
  },
  quantity: {
    type: Number,
    required: true,
  },
});

defineEmits(["update:quantity", "remove"]);

const { formatPrice } = useCurrency();
</script>
