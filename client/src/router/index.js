import { createRouter, createWebHistory } from "vue-router";
import CartView from "../views/CartView.vue";
import CatalogView from "../views/CatalogView.vue";
import CheckoutView from "../views/CheckoutView.vue";
import ProductView from "../views/ProductView.vue";
import SuccessView from "../views/SuccessView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      name: "catalog",
      component: CatalogView,
    },
    {
      path: "/product/:id",
      name: "product",
      component: ProductView,
      props: true,
    },
    {
      path: "/cart",
      name: "cart",
      component: CartView,
    },
    {
      path: "/checkout",
      name: "checkout",
      component: CheckoutView,
    },
    {
      path: "/success",
      name: "success",
      component: SuccessView,
    },
  ],
  scrollBehavior() {
    return { top: 0 };
  },
});

export default router;
