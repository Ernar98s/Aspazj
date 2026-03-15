<template>
  <section class="grid justify-items-start gap-4 rounded-[30px] border border-slate-200 bg-white p-8 shadow-[0_24px_60px_-38px_rgba(15,23,42,0.18)]">
    <h2 class="text-2xl font-semibold tracking-tight text-slate-950">{{ title }}</h2>
    <p class="max-w-xl text-sm leading-6 text-slate-500">{{ description }}</p>
    <RouterLink
      v-if="actionTo"
      :to="actionTo"
      class="inline-flex items-center justify-center rounded-2xl bg-[#c10073] px-5 py-3 text-sm font-semibold text-white shadow-[0_18px_34px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060]"
    >
      {{ actionLabel }}
    </RouterLink>
  </section>
</template>

<script setup>
import { RouterLink } from "vue-router";

defineProps({
  title: {
    type: String,
    required: true,
  },
  description: {
    type: String,
    required: true,
  },
  actionLabel: {
    type: String,
    default: "",
  },
  actionTo: {
    type: String,
    default: "",
  },
});
</script>
