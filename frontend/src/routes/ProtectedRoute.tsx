import type { ReactNode } from "react";
import { useAuth } from "../hooks/useAuth";
import { LoginPage } from "../pages/LoginPage";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status, retry } = useAuth();
  if (status === "authenticated") return <>{children}</>;
  if (status === "anonymous") return <LoginPage />;
  return (
    <main className="auth-screen">
      <section className="auth-card" aria-live="polite">
        {status === "loading" ? (
          <p>Checking your session…</p>
        ) : (
          <>
            <h1>Connection unavailable.</h1>
            <p className="auth-description">
              Unable to check your session. Make sure Django is running.
            </p>
            <button className="primary-button auth-submit" onClick={retry}>
              Try again
            </button>
          </>
        )}
      </section>
    </main>
  );
}
