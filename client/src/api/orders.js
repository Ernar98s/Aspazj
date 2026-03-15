import apiClient from "./http";

export async function createOrder(payload) {
  const { data } = await apiClient.post("/orders", payload);
  return data;
}
