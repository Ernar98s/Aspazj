<template>
  <div class="min-h-screen bg-white text-slate-950">
    <AppHeader />
    <main class="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8 lg:py-10">
      <RouterView />
    </main>
  </div>
</template>

<script setup>
import { RouterView } from "vue-router";
import AppHeader from "./components/Header.vue";
</script>
