<template>
  <div class="rounded-[28px] border border-rose-200 bg-rose-50 px-5 py-4 text-rose-700 shadow-[0_18px_40px_-30px_rgba(225,29,72,0.3)]">
    <strong class="block text-sm font-semibold">{{ title }}</strong>
    <p class="mt-1 text-sm">{{ message }}</p>
  </div>
</template>

<script setup>
defineProps({
  title: {
    type: String,
    default: "Ошибка",
  },
  message: {
    type: String,
    required: true,
  },
});
</script>
