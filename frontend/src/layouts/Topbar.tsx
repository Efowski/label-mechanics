import { Menu, Search, Bell } from "lucide-react";
import type { Page } from "../types/navigation";
export function Topbar({ page, open }: { page: Page; open: () => void }) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button className="menu-toggle" onClick={open} aria-label="Open menu">
          <Menu size={22} />
        </button>
        <span>Workspace</span>
        <span className="slash">/</span>
        <strong>{page}</strong>
      </div>
      <div className="topbar-right">
        <label className="search">
          <Search size={17} />
          <input
            aria-label="Search"
            placeholder="Search workspace..."
            disabled
            title="Search not yet implemented"
          />
          <kbd>⌘ K</kbd>
        </label>
        <button
          className="icon-button"
          aria-label="Notifications"
          disabled
          title="Notifications coming soon"
        >
          <Bell size={19} />
        </button>
        <div className="top-avatar">LM</div>
      </div>
    </header>
  );
}
