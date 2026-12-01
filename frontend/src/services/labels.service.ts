import { api } from "./api";
export const labelsService = {
  list: () => api<unknown>("/labels/"),
  detail: (id: number) => api<unknown>(`/labels/${id}/`),
};
