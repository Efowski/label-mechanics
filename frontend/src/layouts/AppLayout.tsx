import { useLabel } from "../hooks/useLabel";
import { useState } from "react";
import type { ReactNode } from "react";
import type { Page } from "../types/navigation";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

interface AppLayoutProps {
  page: Page;
  selectPage: (page: Page) => void;
  children: ReactNode;
}

export function AppLayout({ page, selectPage, children }: AppLayoutProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { status, activeLabel, retry } = useLabel();
  return (
    <div className="app-shell">
      {menuOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close menu"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <Sidebar
        page={page}
        menuOpen={menuOpen}
        close={() => setMenuOpen(false)}
        selectPage={(next) => {
          selectPage(next);
          setMenuOpen(false);
        }}
      />
      <main className="main">
        <Topbar page={page} open={() => setMenuOpen(true)} />
        <div className="content">
          {status === "loading" ? (
            <section className="panel label-state" role="status">
              Loading your record labels…
            </section>
          ) : status === "error" ? (
            <section className="panel label-state" role="alert">
              <h2>Unable to load record labels.</h2>
              <p>Check your connection and try again.</p>
              <button className="primary-button" onClick={retry}>
                Try again
              </button>
            </section>
          ) : !activeLabel ? (
            <section className="panel label-state">
              <h2>No record labels yet.</h2>
              <p>
                Your account is not assigned to a record label. Contact your
                administrator.
              </p>
              <button className="primary-button" onClick={retry}>
                Refresh labels
              </button>
            </section>
          ) : (
            <>
              <div className="demo-notice">
                <span className="demo-dot" /> Active label is connected ·
                Dashboard and module data are still demonstrative.
              </div>
              <div key={activeLabel.id}>{children}</div>
            </>
          )}
          <footer>
            LABEL MECHANICS <span>© 2026 · Interface preview v0.4</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
