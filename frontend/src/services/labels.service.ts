import { api } from "./api";
import type { Label } from "../types/label";

export const labelsService = {
  list: () => api<Label[]>("/labels/"),
  detail: (id: number) => api<Label>(`/labels/${id}/`),
};
