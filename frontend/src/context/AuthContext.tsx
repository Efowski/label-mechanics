import { createContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import type { User } from "../types/auth";
import { authService } from "../services/auth.service";
import { ApiError } from "../services/api";

type AuthState =
  | { status: "loading" | "anonymous" | "error"; user: null }
  | { status: "authenticated"; user: User };

type AuthContextValue = AuthState & {
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  retry: () => void;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    status: "loading",
    user: null,
  });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    authService.me().then(
      (user) => {
        if (active) setState({ status: "authenticated", user });
      },
      (error: unknown) => {
        if (!active) return;
        const anonymous =
          error instanceof ApiError && [401, 403].includes(error.status);
        setState({ status: anonymous ? "anonymous" : "error", user: null });
      },
    );
    return () => {
      active = false;
    };
  }, [attempt]);

  async function login(username: string, password: string) {
    const user = await authService.login(username, password);
    setState({ status: "authenticated", user });
  }

  async function logout() {
    await authService.logout();
    setState({ status: "anonymous", user: null });
  }

  function retry() {
    setState({ status: "loading", user: null });
    setAttempt((value) => value + 1);
  }

  return (
    <AuthContext.Provider value={{ ...state, login, logout, retry }}>
      {children}
    </AuthContext.Provider>
  );
}
