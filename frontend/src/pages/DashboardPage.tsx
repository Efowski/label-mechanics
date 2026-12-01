import { useLabel } from "../hooks/useLabel";
import { Plus } from "lucide-react";
import type { Page } from "../types/navigation";
import { DashboardStats } from "../features/dashboard/components/DashboardStats";
import { DashboardCharts } from "../features/dashboard/components/DashboardCharts";
import { DashboardActivity } from "../features/dashboard/components/DashboardActivity";
export function DashboardPage({
  selectPage,
}: {
  selectPage: (page: Page) => void;
}) {
  const { activeLabel } = useLabel();
  return (
    <>
      {" "}
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            OVERVIEW <span> / </span> {activeLabel?.name.toUpperCase()}
          </div>
          <h1>
            Dashboard<span className="heading-period">.</span>
          </h1>
          <p>A clear view of your label's performance.</p>
        </div>
        <div className="heading-actions">
          <select
            defaultValue="Last 12 months"
            disabled
            title="Demo period"
            aria-label="Period"
          >
            <option>Last 12 months</option>
            <option>Year to date</option>
            <option>Last 30 days</option>
          </select>
          <button
            className="primary-button"
            onClick={() => selectPage("Releases")}
          >
            <Plus size={17} /> View releases
          </button>
        </div>
      </div>
      <DashboardStats />
      <DashboardCharts />
      <DashboardActivity selectPage={selectPage} />
    </>
  );
}
