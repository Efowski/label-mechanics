import { LabelSelector } from "../components/ui/LabelSelector";
import { useState } from "react";
import { Menu, Search, Bell, LogOut } from "lucide-react";
import type { Page } from "../types/navigation";
import { useAuth } from "../hooks/useAuth";

export function Topbar({ page, open }: { page: Page; open: () => void }) {
  const { user, logout } = useAuth();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function signOut() {
    if (pending) return;
    setPending(true);
    setError("");
    try {
      await logout();
    } catch {
      setError("Sign out failed. Try again.");
      setPending(false);
    }
  }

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
        <LabelSelector />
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
        <div className="top-avatar" aria-hidden="true">
          {user?.username.slice(0, 2).toUpperCase()}
        </div>
        <span className="auth-username" title={user?.username}>
          {user?.username}
        </span>
        <div className="auth-logout-wrap">
          <button
            className="auth-logout"
            onClick={signOut}
            disabled={pending}
            aria-label="Log out"
          >
            <LogOut size={16} />
            <span>{pending ? "Signing out…" : "Logout"}</span>
          </button>
          {error && (
            <p className="auth-logout-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </header>
  );
}
