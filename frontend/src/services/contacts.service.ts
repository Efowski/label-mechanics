import { api } from "./api";
export const contactsService = {
  list: () => api<unknown>("/contacts/"),
  detail: (id: number) => api<unknown>(`/contacts/${id}/`),
};
