import apiClient from "./http";

export async function fetchProducts(params) {
  const { data } = await apiClient.get("/products", { params });
  return data;
}

export async function fetchProductById(id) {
  const { data } = await apiClient.get(`/products/${id}`);
  return data;
}

export async function fetchCategories() {
  const { data } = await apiClient.get("/categories");
  return data;
}
