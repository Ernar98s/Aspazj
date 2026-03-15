<template>
  <section class="grid gap-6">
    <Loader v-if="isLoading" label="Загружаю карточку товара..." />
    <ErrorMessage v-else-if="errorMessage" :message="errorMessage" />

    <article v-else-if="product" class="grid overflow-hidden rounded-[34px] border border-slate-200 bg-white shadow-[0_30px_80px_-42px_rgba(15,23,42,0.18)] lg:grid-cols-[minmax(320px,540px)_minmax(0,1fr)]">
      <div class="bg-slate-100">
        <img v-if="product.image" :src="product.image" :alt="product.title" class="h-full w-full object-cover" />
        <div v-else class="flex min-h-[340px] items-center justify-center text-sm font-medium text-slate-400">Нет изображения</div>
      </div>

      <div class="grid gap-6 p-6 sm:p-8">
        <div class="space-y-3">
          <p class="text-xs font-semibold uppercase tracking-[0.18em] text-[#c10073]">{{ product.category }}</p>
          <h1 class="text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">{{ product.title }}</h1>
          <p class="text-4xl font-semibold tracking-tight text-slate-950">{{ formatPrice(product.price) }}</p>
          <p class="text-sm font-medium text-slate-500">Остаток: {{ product.stock }}</p>
        </div>

        <div class="flex flex-col gap-3 sm:flex-row">
          <button
            class="inline-flex items-center justify-center rounded-2xl bg-[#c10073] px-5 py-3 text-sm font-semibold text-white shadow-[0_18px_34px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:shadow-none"
            type="button"
            :disabled="product.stock <= 0"
            @click="addToCart"
          >
            Добавить в корзину
          </button>
          <RouterLink to="/cart" class="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-5 py-3 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-950">
            Перейти в корзину
          </RouterLink>
        </div>

        <section class="grid gap-3 rounded-[28px] border border-slate-200 bg-slate-50/70 p-6">
          <h2 class="text-lg font-semibold tracking-tight text-slate-950">Описание</h2>
          <p class="text-sm leading-7 text-slate-600">{{ product.description || "Описание отсутствует." }}</p>
        </section>
      </div>
    </article>
  </section>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { fetchProductById } from "../api/products";
import ErrorMessage from "../components/ErrorMessage.vue";
import Loader from "../components/Loader.vue";
import { useCurrency } from "../composables/useCurrency";
import { useCartStore } from "../stores/cart";
import { useCatalogStore } from "../stores/catalog";

const props = defineProps({
  id: {
    type: String,
    required: true,
  },
});

const cartStore = useCartStore();
const catalogStore = useCatalogStore();
const { formatPrice } = useCurrency();

const product = ref(null);
const isLoading = ref(false);
const errorMessage = ref("");

async function loadProduct() {
  isLoading.value = true;
  errorMessage.value = "";

  try {
    const response = await fetchProductById(props.id);
    product.value = response.data;
    catalogStore.setProducts([response.data]);
  } catch (error) {
    errorMessage.value = error.response?.data?.error?.message || "Не удалось загрузить товар.";
  } finally {
    isLoading.value = false;
  }
}

function addToCart() {
  if (!product.value) {
    return;
  }

  cartStore.addItem(product.value.id, 1);
}

onMounted(loadProduct);
</script>
