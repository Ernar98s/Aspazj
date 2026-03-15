<template>
  <div class="grid justify-items-center gap-4 rounded-[30px] border border-slate-200 bg-white px-6 py-12 shadow-[0_24px_60px_-38px_rgba(15,23,42,0.18)]">
    <div class="h-10 w-10 animate-spin rounded-full border-4 border-slate-200 border-t-[#c10073]"></div>
    <p class="text-sm font-medium text-slate-500">{{ label }}</p>
  </div>
</template>

<script setup>
defineProps({
  label: {
    type: String,
    default: "Загрузка...",
  },
});
</script>
