<template>
  <section class="grid gap-6">
    <ProductFilters
      v-if="errorMessage"
      :message="errorMessage"
    />
    <Loader v-else-if="isLoading" label="Загружаю товары..." />
    <EmptyState
      v-else-if="!products.length"
      title="Ничего не найдено"
      description="Попробуйте изменить фильтры или строку поиска."
    />
    <template v-else>
      <ProductList :products="products" />

      <div class="flex flex-col items-center justify-center gap-3 rounded-[28px] border border-slate-200 bg-white px-4 py-4 shadow-[0_24px_60px_-38px_rgba(15,23,42,0.14)] sm:flex-row">
        <button
          class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-4 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950 disabled:cursor-not-allowed disabled:opacity-50"
          type="button"
          :disabled="meta.page <= 1"
          @click="setPage(meta.page - 1)"
        >
          Назад
        </button>
        <span class="text-sm font-medium text-slate-500">Страница {{ meta.page }} из {{ meta.totalPages }}</span>
        <button
          class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-4 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950 disabled:cursor-not-allowed disabled:opacity-50"
          type="button"
          :disabled="meta.page >= meta.totalPages"
          @click="setPage(meta.page + 1)"
        >
          Вперед
        </button>
      </div>
    </template>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { fetchProducts } from "../api/products";
import EmptyState from "../components/EmptyState.vue";
import ErrorMessage from "../components/ErrorMessage.vue";
import Loader from "../components/Loader.vue";
import ProductList from "../components/ProductList.vue";
import { useCatalogStore } from "../stores/catalog";

const route = useRoute();
const router = useRouter();
const catalogStore = useCatalogStore();

const filters = reactive({
  search: "",
  category: "",
  sort: "",
  page: 1,
});

const products = ref([]);
const isLoading = ref(false);
const errorMessage = ref("");
const meta = ref({
  page: 1,
  total: 0,
  totalPages: 1,
});

let fetchTimeoutId;

function syncFromQuery() {
  filters.search = typeof route.query.search === "string" ? route.query.search : "";
  filters.category = typeof route.query.category === "string" ? route.query.category : "";
  filters.sort = typeof route.query.sort === "string" ? route.query.sort : "";
  filters.page = Number(route.query.page) > 0 ? Number(route.query.page) : 1;
}

async function loadProducts() {
  isLoading.value = true;
  errorMessage.value = "";

  try {
    const response = await fetchProducts({
      search: filters.search || undefined,
      category: filters.category || undefined,
      sort: filters.sort || undefined,
      page: filters.page,
      limit: 12,
    });

    products.value = response.data;
    catalogStore.setProducts(response.data);
    meta.value = response.meta || meta.value;
  } catch (error) {
    errorMessage.value = error.response?.data?.error?.message || "Не удалось загрузить каталог.";
  } finally {
    isLoading.value = false;
  }
}

function updateQuery() {
  router.replace({
    query: {
      search: filters.search || undefined,
      category: filters.category || undefined,
      sort: filters.sort || undefined,
      page: filters.page > 1 ? String(filters.page) : undefined,
    },
  });
}

function scheduleFetch() {
  clearTimeout(fetchTimeoutId);
  fetchTimeoutId = window.setTimeout(() => {
    updateQuery();
    loadProducts();
  }, 250);
}

function setPage(nextPage) {
  filters.page = nextPage;
}

watch(
  () => [filters.search, filters.category, filters.sort],
  () => {
    filters.page = 1;
    scheduleFetch();
  },
);

watch(
  () => filters.page,
  () => {
    scheduleFetch();
  },
);

watch(
  () => route.query,
  () => {
    syncFromQuery();
  },
);

onMounted(async () => {
  syncFromQuery();
  await loadProducts();
});
</script>
