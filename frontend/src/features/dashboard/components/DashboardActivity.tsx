import { Disc3, Megaphone } from "lucide-react";
import { releases, orders, campaigns } from "../demoData";
import { PanelTitle } from "../../../components/ui/PanelTitle";
import type { Page } from "../../../types/navigation";
export function DashboardActivity({
  selectPage,
}: {
  selectPage: (page: Page) => void;
}) {
  return (
    <>
      <div className="section-grid">
        <section className="panel releases-panel">
          <PanelTitle
            title="Recent releases"
            sub="Your latest catalogue additions"
            onClick={() => selectPage("Releases")}
          />
          <div className="release-list">
            {releases.map((r) => (
              <div className="release-row" key={r.title}>
                <div className={"release-cover " + r.color}>
                  <Disc3 size={21} />
                </div>
                <div className="release-details">
                  <strong>{r.title}</strong>
                  <small>{r.artist}</small>
                </div>
                <span className="release-format">{r.format}</span>
                <span
                  className={
                    "pill " +
                    (r.status === "Released" ? "pill-green" : "pill-amber")
                  }
                >
                  {r.status}
                </span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel orders-panel">
          <PanelTitle
            title="Recent orders"
            sub="Latest sales activity"
            onClick={() => selectPage("Orders")}
          />
          <div className="orders-table">
            <div className="order-head">
              <span>ORDER</span>
              <span>CUSTOMER</span>
              <span>AMOUNT</span>
              <span>STATUS</span>
            </div>
            {orders.map((o) => (
              <div className="order-row" key={o.id}>
                <div>
                  <strong>{o.id}</strong>
                  <small>{o.date}</small>
                </div>
                <span className="customer">{o.customer}</span>
                <strong>{o.amount}</strong>
                <span
                  className={
                    "pill " +
                    (o.status === "Paid"
                      ? "pill-green"
                      : o.status === "Pending"
                        ? "pill-amber"
                        : "pill-blue")
                  }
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
          title="Active campaigns"
          sub="Keep your promotions on track"
          onClick={() => selectPage("Campaigns")}
        />
        <div className="campaign-grid">
          {campaigns.map((c) => (
            <div className="campaign" key={c.name}>
              <div className="campaign-top">
                <div className="campaign-icon">
                  <Megaphone size={18} />
                </div>
                <span className="pill pill-green">{c.status}</span>
              </div>
              <strong>{c.name}</strong>
              <small>{c.channel}</small>
              <div className="progress-head">
                <span>Progress</span>
                <strong>{c.progress}%</strong>
              </div>
              <div className="progress-track">
                <div style={{ width: `${c.progress}%` }} />
              </div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
