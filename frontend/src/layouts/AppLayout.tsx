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
          <div className="demo-notice">
            <span className="demo-dot" /> Signed in · Workspace and dashboard
            data are still demonstrative.
          </div>
          {children}
          <footer>
            LABEL MECHANICS <span>© 2026 · Interface preview v0.3</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
