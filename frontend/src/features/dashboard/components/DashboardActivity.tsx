import { Disc3, Megaphone } from "lucide-react";
import { PanelTitle } from "../../../components/ui/PanelTitle";
import type { Page } from "../../../types/navigation";
import type { DashboardData } from "../data";
export function DashboardActivity({
  data,
  selectPage,
}: {
  data: DashboardData;
  selectPage: (page: Page) => void;
}) {
  const releases = [...data.releases]
    .sort(
      (a, b) =>
        (b.created_at ?? "").localeCompare(a.created_at ?? "") || b.id - a.id,
    )
    .slice(0, 5);
  const orders = [...data.orders]
    .sort((a, b) => b.order_date.localeCompare(a.order_date) || b.id - a.id)
    .slice(0, 5);
  const campaigns = [...data.campaigns]
    .sort((a, b) => b.start_date.localeCompare(a.start_date) || b.id - a.id)
    .slice(0, 6);
  return (
    <>
      <div className="section-grid">
        <section className="panel releases-panel">
          <PanelTitle
            title="Recent releases"
            sub="Latest catalogue additions"
            onClick={() => selectPage("Releases")}
          />
          <div className="release-list">
            {releases.length === 0 && (
              <p className="dashboard-empty">No releases yet.</p>
            )}
            {releases.map((r) => (
              <div className="release-row" key={r.id}>
                <div className="release-cover">
                  <Disc3 size={21} />
                </div>
                <div className="release-details">
                  <strong>{r.title}</strong>
                  <small>{r.artist}</small>
                </div>
                <span className="release-format">
                  {r.catalog_number || "—"}
                </span>
                <span className="pill pill-blue">
                  {r.release_date || "No date"}
                </span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel orders-panel">
          <PanelTitle
            title="Recent orders"
            sub="Latest order activity"
            onClick={() => selectPage("Orders")}
          />
          <div className="orders-table">
            <div className="order-head">
              <span>ORDER</span>
              <span>CONTACT</span>
              <span>CURRENCY</span>
              <span>STATUS</span>
            </div>
            {orders.length === 0 && (
              <p className="dashboard-empty">No orders yet.</p>
            )}
            {orders.map((o) => (
              <div className="order-row" key={o.id}>
                <div>
                  <strong>#{o.id}</strong>
                  <small>{o.order_date}</small>
                </div>
                <span className="customer">
                  {o.contact ? `#${o.contact}` : "—"}
                </span>
                <strong>{o.currency}</strong>
                <span
                  className={`pill ${["paid", "shipped", "completed"].includes(o.status) ? "pill-green" : "pill-amber"}`}
                >
                  {o.status}
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>
      <section className="panel campaigns-panel">
        <PanelTitle
          title="Recent campaigns"
          sub="Latest campaign start dates"
          onClick={() => selectPage("Campaigns")}
        />
        <div className="campaign-grid">
          {campaigns.length === 0 && (
            <p className="dashboard-empty">No campaigns yet.</p>
          )}
          {campaigns.map((c) => (
            <div className="campaign" key={c.id}>
              <div className="campaign-top">
                <div className="campaign-icon">
                  <Megaphone size={18} />
                </div>
              </div>
              <strong>{c.name}</strong>
              <small>{c.channel || "No channel specified"}</small>
              <small>
                {c.start_date} – {c.end_date || "No end date"}
              </small>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
