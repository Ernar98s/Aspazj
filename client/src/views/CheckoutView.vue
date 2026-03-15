<template>
  <section class="grid gap-6">
    <div class="space-y-2">
      <p class="text-sm font-medium uppercase tracking-[0.22em] text-[#c10073]">AspazJ</p>
      <h1 class="text-3xl font-semibold tracking-tight text-slate-950">Оформление заказа</h1>
    </div>

    <Loader
      v-if="isLoadingProducts"
      label="Подготавливаю заказ..."
    />

    <EmptyState
      v-else-if="!cartProducts.length"
      title="Нет товаров для оформления"
      description="Сначала добавьте товары в корзину."
      action-label="Перейти в каталог"
      action-to="/"
    />

    <div v-else class="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px] xl:items-start">
      <form class="grid gap-4 rounded-[30px] border border-slate-200 bg-white p-6 shadow-[0_28px_70px_-38px_rgba(15,23,42,0.18)]" @submit.prevent="submitOrder">
        <label class="grid gap-2">
          <span class="text-sm font-medium text-slate-600">Имя</span>
          <input v-model.trim="form.customerName" type="text" required class="h-12 rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm text-slate-950 outline-none transition focus:border-[#c10073] focus:bg-white focus:ring-4 focus:ring-[#c10073]/10" />
        </label>

        <label class="grid gap-2">
          <span class="text-sm font-medium text-slate-600">Телефон</span>
          <input v-model.trim="form.phone" type="tel" required class="h-12 rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm text-slate-950 outline-none transition focus:border-[#c10073] focus:bg-white focus:ring-4 focus:ring-[#c10073]/10" />
        </label>

        <label class="grid gap-2">
          <span class="text-sm font-medium text-slate-600">Адрес доставки</span>
          <input v-model.trim="form.address" type="text" placeholder="Город, улица, дом" class="h-12 rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm text-slate-950 outline-none transition placeholder:text-slate-400 focus:border-[#c10073] focus:bg-white focus:ring-4 focus:ring-[#c10073]/10" />
        </label>

        <label class="grid gap-2">
          <span class="text-sm font-medium text-slate-600">Комментарий</span>
          <textarea
            v-model.trim="form.comment"
            rows="5"
            placeholder="Дополнительные пожелания по заказу"
            class="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-950 outline-none transition placeholder:text-slate-400 focus:border-[#c10073] focus:bg-white focus:ring-4 focus:ring-[#c10073]/10"
          />
        </label>

        <ErrorMessage v-if="errorMessage" :message="errorMessage" />

        <button
          class="inline-flex w-full items-center justify-center rounded-2xl bg-[#c10073] px-5 py-3 text-sm font-semibold text-white shadow-[0_18px_34px_-18px_rgba(193,0,115,0.75)] transition hover:bg-[#a00060] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:shadow-none"
          type="submit"
          :disabled="isSubmitting"
        >
          {{ isSubmitting ? "Отправка..." : "Подтвердить заказ" }}
        </button>
      </form>

      <OrderSummary
        title="Проверка заказа"
        :items="cartProducts"
        :total-amount="totalAmount"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { createOrder } from "../api/orders";
import EmptyState from "../components/EmptyState.vue";
import ErrorMessage from "../components/ErrorMessage.vue";
import Loader from "../components/Loader.vue";
import OrderSummary from "../components/OrderSummary.vue";
import { useCartStore } from "../stores/cart";
import { useCatalogStore } from "../stores/catalog";

const router = useRouter();
const cartStore = useCartStore();
const catalogStore = useCatalogStore();

const form = reactive({
  customerName: "",
  phone: "",
  address: "",
  comment: "",
});

const isSubmitting = ref(false);
const isLoadingProducts = ref(false);
const errorMessage = ref("");

const cartProducts = computed(() => {
  return cartStore.items
    .map((item) => {
      const product = catalogStore.productsMap.get(item.productId);
      return product ? { product, quantity: item.quantity } : null;
    })
    .filter(Boolean);
});

const totalAmount = computed(() => {
  return cartProducts.value.reduce((sum, item) => {
    return sum + Number(item.product.price) * item.quantity;
  }, 0);
});

async function submitOrder() {
  isSubmitting.value = true;
  errorMessage.value = "";

  try {
    const response = await createOrder({
      customerName: form.customerName,
      phone: form.phone,
      address: form.address,
      comment: form.comment,
      items: cartStore.items,
    });

    cartStore.clearCart();
    await router.push({
      name: "success",
      query: {
        orderId: String(response.data.id),
        warning: response.meta?.warning ? "telegram" : undefined,
      },
    });
  } catch (error) {
    errorMessage.value = error.response?.data?.error?.message || "Не удалось оформить заказ.";
  } finally {
    isSubmitting.value = false;
  }
}

onMounted(async () => {
  if (cartStore.items.length) {
    isLoadingProducts.value = true;
    await catalogStore.ensureProducts(cartStore.items.map((item) => item.productId));
    isLoadingProducts.value = false;
  }
});
</script>
