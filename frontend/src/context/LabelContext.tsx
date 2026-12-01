import { createContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useAuth } from "../hooks/useAuth";
import { labelsService } from "../services/labels.service";
import type { Label } from "../types/label";

type LabelState = {
  status: "loading" | "ready" | "error";
  labels: Label[];
  activeLabel: Label | null;
};

type LabelContextValue = LabelState & {
  selectLabel: (id: number) => void;
  retry: () => void;
};

export const LabelContext = createContext<LabelContextValue | null>(null);

function remember(key: string, id: number | null) {
  try {
    if (id === null) localStorage.removeItem(key);
    else localStorage.setItem(key, String(id));
  } catch {
    // Storage is optional; selection still works in memory.
  }
}

function restore(key: string) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function LabelProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <UserLabelProvider key={user.id} userId={user.id}>
      {children}
    </UserLabelProvider>
  );
}

function UserLabelProvider({
  children,
  userId,
}: {
  children: ReactNode;
  userId: number;
}) {
  const key = `label-mechanics.active-label.${userId}`;
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<LabelState>({
    status: "loading",
    labels: [],
    activeLabel: null,
  });

  useEffect(() => {
    let active = true;
    labelsService.list().then(
      (labels) => {
        if (!active) return;
        if (!Array.isArray(labels)) {
          setState({ status: "error", labels: [], activeLabel: null });
          return;
        }
        const saved = restore(key);
        const selected =
          labels.find((label) => String(label.id) === saved) ??
          labels[0] ??
          null;
        remember(key, selected?.id ?? null);
        setState({ status: "ready", labels, activeLabel: selected });
      },
      () => {
        if (active)
          setState({ status: "error", labels: [], activeLabel: null });
      },
    );
    return () => {
      active = false;
    };
  }, [key, attempt]);

  function selectLabel(id: number) {
    const selected = state.labels.find((label) => label.id === id);
    if (state.status !== "ready" || !selected) return;
    remember(key, selected.id);
    setState((previous) => ({ ...previous, activeLabel: selected }));
  }

  function retry() {
    setState({ status: "loading", labels: [], activeLabel: null });
    setAttempt((previous) => previous + 1);
  }

  return (
    <LabelContext.Provider value={{ ...state, selectLabel, retry }}>
      {children}
    </LabelContext.Provider>
  );
}
