import { useState } from "react";
import type { ReactNode } from "react";
import type { Page } from "../types/navigation";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
export function AppLayout({
  page,
  selectPage,
  children,
}: {
  page: Page;
  selectPage: (page: Page) => void;
  children: ReactNode;
}) {
  const [menuOpen, setMenuOpen] = useState(false);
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
        selectPage={(p) => {
          selectPage(p);
          setMenuOpen(false);
        }}
      />
      <main className="main">
        <Topbar page={page} open={() => setMenuOpen(true)} />
        <div className="content">
          <div className="demo-notice">
            <span className="demo-dot" /> UI preview · Sample data only — Django
            API integration is next.
          </div>
          {children}
          <footer>
            LABEL MECHANICS <span>© 2026 · Interface preview v0.2</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
