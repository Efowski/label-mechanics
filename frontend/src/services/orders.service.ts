import { api } from "./api";
export const ordersService = {
  list: () => api<unknown>("/orders/"),
  detail: (id: number) => api<unknown>(`/orders/${id}/`),
};
