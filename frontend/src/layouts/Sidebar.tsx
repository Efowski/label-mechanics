import { X, ChevronDown, CircleHelp, MoreHorizontal } from "lucide-react";
import { nav } from "../routes/navigation";
import type { Page } from "../types/navigation";
export function Sidebar({
  page,
  menuOpen,
  close,
  selectPage,
}: {
  page: Page;
  menuOpen: boolean;
  close: () => void;
  selectPage: (page: Page) => void;
}) {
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
        <div className="workspace-icon">N</div>
        <div className="workspace-text">
          <strong>Northbound Records</strong>
          <small>Demo workspace</small>
        </div>
        <ChevronDown size={15} />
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
          <div className="avatar">LM</div>
          <div>
            <strong>Demo User</strong>
            <small>Workspace owner</small>
          </div>
          <MoreHorizontal size={18} />
        </div>
      </div>
    </aside>
  );
}
