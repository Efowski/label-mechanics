import { api } from "./api";
import type { User, AuthMessage } from "../types/auth";

export const authService = {
  csrf: () => api<AuthMessage>("/auth/csrf/"),
  me: () => api<User>("/auth/me/"),
  login: async (username: string, password: string) => {
    await api<AuthMessage>("/auth/csrf/");
    return api<User>("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  logout: async () => {
    await api<AuthMessage>("/auth/csrf/");
    return api<AuthMessage>("/auth/logout/", { method: "POST" });
  },
};
