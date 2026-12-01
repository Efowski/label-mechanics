import { useLabel } from "../hooks/useLabel";
import { ArrowRight, LayoutDashboard } from "lucide-react";
import { nav } from "../routes/navigation";
import type { Page } from "../types/navigation";
export function ModulePage({
  page,
  selectPage,
}: {
  page: Page;
  selectPage: (page: Page) => void;
}) {
  const { activeLabel } = useLabel();
  return (
    <section className="module-view">
      <div className="eyebrow">
        {activeLabel?.name.toUpperCase()} / {page.toUpperCase()}
      </div>
      <h1>
        {page}
        <span className="heading-period">.</span>
      </h1>
      <p>
        This section is part of the next implementation phase. The navigation
        and shared layout are ready; data forms and Django integration will
        follow.
      </p>
      <div className="module-placeholder">
        <div className="module-icon">
          {(() => {
            const Icon =
              nav.find((n) => n.name === page)?.icon || LayoutDashboard;
            return <Icon size={27} />;
          })()}
        </div>
        <h2>{page} workspace</h2>
        <p>Designed to use your existing Label Mechanics API.</p>
        <button
          className="outline-button"
          onClick={() => selectPage("Dashboard")}
        >
          Back to dashboard <ArrowRight size={16} />
        </button>
      </div>
    </section>
  );
}
