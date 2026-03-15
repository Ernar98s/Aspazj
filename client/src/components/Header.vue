<template>
  <header class="sticky top-0 z-30 border-b border-slate-200/80 bg-white/98 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl items-center gap-3 px-4 py-4 sm:px-6 lg:px-8">
      <RouterLink to="/" class="shrink-0">
        <img
          src="../assets/logo-aspazj.svg"
          alt="AspazJ"
          class="h-12 w-auto object-contain"
        />
      </RouterLink>

      <div class="min-w-0 flex-1">
        <div class="flex items-center gap-3 rounded-[22px] border border-slate-200 bg-white px-3 py-2 shadow-[0_18px_44px_-28px_rgba(15,23,42,0.18)]">
          <ProductFilters
            v-if="route.name === 'catalog'"
            v-model:search="filters.search"
            v-model:category="filters.category"
            v-model:sort="filters.sort"
            :categories="categories"
            class="min-w-0 flex-1"
          />

          <div class="h-9 w-px shrink-0 bg-slate-200"></div>

          <RouterLink
            to="/cart"
            class="relative inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl text-slate-700 transition hover:bg-slate-50 hover:text-[#c10073]"
          >
            <Icon icon="solar:cart-large-4-linear" class="h-6 w-6" />
            <span class="absolute -right-1 -top-1 inline-flex h-6 min-w-6 items-center justify-center rounded-full bg-[#c10073] px-1.5 text-[11px] font-semibold text-white shadow-[0_12px_24px_-12px_rgba(193,0,115,0.9)]">
              {{ cartStore.totalItems }}
            </span>
          </RouterLink>
        </div>
      </div>
    </div>
  </header>
</template>

<script setup>
import { Icon } from "@iconify/vue";
import { onMounted, reactive, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { fetchCategories } from "../api/products";
import { useCartStore } from "../stores/cart";
import ProductFilters from "./ProductFilters.vue";

const route = useRoute();
const router = useRouter();
const cartStore = useCartStore();
const categories = ref([]);
const filters = reactive({
  search: "",
  category: "",
  sort: "",
});

let searchTimeoutId;

function syncFromQuery() {
  filters.search = typeof route.query.search === "string" ? route.query.search : "";
  filters.category = typeof route.query.category === "string" ? route.query.category : "";
  filters.sort = typeof route.query.sort === "string" ? route.query.sort : "";
}

function updateQuery() {
  if (route.name !== "catalog") {
    return;
  }

  router.replace({
    query: {
      ...route.query,
      search: filters.search || undefined,
      category: filters.category || undefined,
      sort: filters.sort || undefined,
      page: undefined,
    },
  });
}

watch(
  () => route.query,
  () => {
    syncFromQuery();
  },
);

watch(
  () => filters.search,
  () => {
    clearTimeout(searchTimeoutId);
    searchTimeoutId = window.setTimeout(updateQuery, 250);
  },
);

watch(
  () => [filters.category, filters.sort],
  () => {
    updateQuery();
  },
);

onMounted(async () => {
  syncFromQuery();
  const response = await fetchCategories();
  categories.value = response.data;
});
</script>
