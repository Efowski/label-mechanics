import { useLabel } from "../hooks/useLabel";
import { X, CircleHelp } from "lucide-react";
import { nav } from "../routes/navigation";
import type { Page } from "../types/navigation";
import { useAuth } from "../hooks/useAuth";

interface SidebarProps {
  page: Page;
  menuOpen: boolean;
  close: () => void;
  selectPage: (page: Page) => void;
}

export function Sidebar({ page, menuOpen, close, selectPage }: SidebarProps) {
  const { user } = useAuth();
  const { activeLabel, status } = useLabel();
  return (
    <aside className={"sidebar " + (menuOpen ? "open" : "")}>
      <div className="brand">
        <div className="brand-symbol">
          LM<span>.</span>
        </div>
        <div>
          <strong>Label Mechanics</strong>
          <small>RECORD LABEL OS</small>
        </div>
        <button
          className="mobile-close"
          onClick={close}
          aria-label="Close navigation"
        >
          <X size={19} />
        </button>
      </div>
      <div className="workspace">
        <div className="workspace-icon">
          {activeLabel?.name.slice(0, 1).toUpperCase() ?? "—"}
        </div>
        <div className="workspace-text">
          <strong>
            {activeLabel?.name ??
              (status === "loading" ? "Loading…" : "No active label")}
          </strong>
          <small>{activeLabel?.currency ?? "Workspace"}</small>
        </div>
      </div>
      <div className="nav-caption">WORKSPACE</div>
      <nav aria-label="Main navigation">
        {nav.map((item) => (
          <button
            key={item.name}
            className={"nav-item " + (page === item.name ? "active" : "")}
            onClick={() => selectPage(item.name)}
          >
            <item.icon size={18} strokeWidth={1.8} />
            <span>{item.name}</span>
            {page === item.name && <span className="nav-dot" />}
          </button>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="help">
          <CircleHelp size={19} />
          <div>
            <strong>Need a hand?</strong>
            <small>Support coming soon</small>
          </div>
        </div>
        <div className="profile">
          <div className="avatar">
            {user?.username.slice(0, 2).toUpperCase()}
          </div>
          <div>
            <strong>{user?.username}</strong>
            <small>Signed in</small>
          </div>
        </div>
      </div>
    </aside>
  );
}
