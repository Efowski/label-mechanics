import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { useLabel } from "../hooks/useLabel";
import type { Page } from "../types/navigation";
import { loadDashboard, type DashboardData } from "../features/dashboard/data";
import { DashboardStats } from "../features/dashboard/components/DashboardStats";
import { DashboardCharts } from "../features/dashboard/components/DashboardCharts";
import { DashboardActivity } from "../features/dashboard/components/DashboardActivity";
import type { Label } from "../types/label";
export function DashboardPage({
  selectPage,
}: {
  selectPage: (page: Page) => void;
}) {
  const { activeLabel } = useLabel();
  return activeLabel ? (
    <Workspace
      key={activeLabel.id}
      label={activeLabel}
      selectPage={selectPage}
    />
  ) : null;
}
function Workspace({
  label,
  selectPage,
}: {
  label: Label;
  selectPage: (page: Page) => void;
}) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [selected, setSelected] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    loadDashboard(label.id, controller.signal).then(
      (result) => {
        if (!controller.signal.aborted) setData(result);
      },
      () => {
        if (!controller.signal.aborted) setError(true);
      },
    );
    return () => controller.abort();
  }, [label.id, attempt]);
  const currencies = data
    ? Array.from(
        new Set([
          ...Object.keys(data.summary.currencies),
          ...Object.keys(data.timeline.currencies),
        ]),
      ).sort()
    : [];
  const currency = currencies.includes(selected)
    ? selected
    : currencies.includes(label.currency)
      ? label.currency
      : (currencies[0] ?? label.currency);
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            OVERVIEW <span> / </span> {label.name.toUpperCase()}
          </div>
          <h1>
            Dashboard<span className="heading-period">.</span>
          </h1>
          <p>
            {data
              ? `${data.timeline.date_from} – ${data.timeline.date_to} · Financial reporting period`
              : "A clear view of your label's performance."}
          </p>
        </div>
        <div className="heading-actions">
          {currencies.length > 0 && (
            <select
              aria-label="Currency"
              value={currency}
              onChange={(e) => setSelected(e.target.value)}
            >
              {currencies.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          )}
          <button
            className="primary-button"
            onClick={() => selectPage("Releases")}
          >
            <Plus size={17} /> View releases
          </button>
        </div>
      </div>
      {error ? (
        <section className="panel label-state" role="alert">
          <h2>Unable to load dashboard.</h2>
          <p>Check your session and connection, then try again.</p>
          <button
            className="primary-button"
            onClick={() => {
              setError(false);
              setData(null);
              setAttempt((n) => n + 1);
            }}
          >
            Try again
          </button>
        </section>
      ) : !data ? (
        <section className="panel label-state" role="status">
          Loading dashboard…
        </section>
      ) : (
        <>
          <DashboardStats
            totals={data.summary.currencies[currency]}
            currency={currency}
            releaseCount={data.releases.length}
          />
          <DashboardCharts
            months={data.timeline.currencies[currency] ?? []}
            currency={currency}
          />
          <DashboardActivity data={data} selectPage={selectPage} />
        </>
      )}
    </>
  );
}
