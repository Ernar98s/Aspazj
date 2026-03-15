<template>
  <section class="flex flex-col gap-3 md:flex-row md:items-center">
    <label class="block md:w-[420px] lg:w-[520px]">
        <input
          :value="search"
          type="search"
          placeholder="Поиск по названию товара"
          class="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm text-slate-950 outline-none transition placeholder:text-slate-400 focus:border-[#c10073] focus:ring-4 focus:ring-[#c10073]/10"
          @input="$emit('update:search', $event.target.value)"
        />
    </label>

    <label class="block md:w-[220px] lg:w-[260px]">
        <select
          :value="category"
          class="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm text-slate-950 outline-none transition focus:border-[#c10073] focus:ring-4 focus:ring-[#c10073]/10"
          @change="$emit('update:category', $event.target.value)"
        >
          <option value="">Категория</option>
          <option v-for="item in categories" :key="item" :value="item">
            {{ item }}
          </option>
        </select>
    </label>

    <div class="inline-flex items-center gap-1 self-start rounded-2xl border border-slate-200 bg-white p-1 shadow-[0_16px_34px_-24px_rgba(15,23,42,0.18)]">
      <button
        v-for="option in sortOptions"
        :key="option.value"
        type="button"
        :title="option.label"
        :aria-label="option.label"
        :class="[
          'inline-flex h-10 w-10 items-center justify-center rounded-xl transition',
          sort === option.value
            ? 'bg-[#c10073] text-white shadow-[0_14px_28px_-14px_rgba(193,0,115,0.9)]'
            : 'text-slate-500 hover:bg-slate-50 hover:text-slate-950',
        ]"
        @click="$emit('update:sort', option.value)"
      >
        <Icon :icon="option.icon" class="h-5 w-5" />
      </button>
    </div>
  </section>
</template>

<script setup>
import { Icon } from "@iconify/vue";

defineProps({
  search: {
    type: String,
    default: "",
  },
  category: {
    type: String,
    default: "",
  },
  sort: {
    type: String,
    default: "",
  },
  categories: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["update:search", "update:category", "update:sort"]);

const sortOptions = [
  {
    value: "",
    label: "Сначала новые",
    icon: "solar:sort-by-time-linear",
  },
  {
    value: "price_desc",
    label: "Цена по убыванию",
    icon: "solar:sort-from-top-to-bottom-linear",
  },
  {
    value: "price_asc",
    label: "Цена по возрастанию",
    icon: "solar:sort-from-bottom-to-top-linear",
  },
];
</script>
