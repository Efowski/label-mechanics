import { api } from "./api";
export const authService = {
  csrf: () => api<unknown>("/auth/csrf/"),
  me: () => api<unknown>("/auth/me/"),
  login: async (username: string, password: string) => {
    await api("/auth/csrf/");
    return api<unknown>("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  logout: () => api<unknown>("/auth/logout/", { method: "POST" }),
};
