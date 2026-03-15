<template>
  <section class="grid gap-6">
    <div class="grid justify-items-start gap-4 rounded-[34px] border border-slate-200 bg-white p-8 shadow-[0_30px_80px_-42px_rgba(15,23,42,0.18)]">
      <p class="text-sm font-medium uppercase tracking-[0.22em] text-[#c10073]">AspazJ</p>
      <h1 class="text-3xl font-semibold tracking-tight text-slate-950">Заказ успешно создан</h1>
      <p class="text-sm leading-6 text-slate-500">Заказ №{{ orderId }} сохранен на backend и добавлен в SQLite.</p>
      <p v-if="warning" class="text-sm font-medium text-amber-600">
        Telegram-уведомление не отправилось, но сам заказ сохранен.
      </p>
      <div class="flex flex-col gap-3 sm:flex-row">
        <RouterLink
          to="/"
          class="inline-flex items-center justify-center rounded-2xl bg-[#c10073] px-5 py-3 text-sm font-semibold text-white shadow-[0_18px_34px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060]"
        >
          Вернуться в каталог
        </RouterLink>
        <RouterLink
          to="/cart"
          class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-5 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950"
        >
          Открыть корзину
        </RouterLink>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from "vue";
import { RouterLink, useRoute } from "vue-router";

const route = useRoute();

const orderId = computed(() => route.query.orderId || "...");
const warning = computed(() => route.query.warning === "telegram");
</script>
