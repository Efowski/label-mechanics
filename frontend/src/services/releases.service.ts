import { api } from "./api";
export const releasesService = {
  list: () => api<unknown>("/releases/"),
  detail: (id: number) => api<unknown>(`/releases/${id}/`),
};
