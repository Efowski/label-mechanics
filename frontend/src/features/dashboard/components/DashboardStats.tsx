import { ArrowUpRight, Disc3 } from "lucide-react";
import { formatMoney, type Totals } from "../data";
export function DashboardStats({
  totals,
  currency,
  releaseCount,
}: {
  totals?: Totals;
  currency: string;
  releaseCount: number;
}) {
  const cards = [
    ["Total income", totals?.income],
    ["Total expenses", totals?.expenses],
    ["Balance", totals?.balance],
  ];
  return (
    <div className="stats-grid">
      {cards.map(([label, value]) => (
        <div className="stat-card" key={label}>
          <div className="stat-top">
            <span>{label}</span>
            <span className="stat-icon">
              <ArrowUpRight size={16} />
            </span>
          </div>
          <strong>
            {value === undefined ? "—" : formatMoney(value, currency)}
          </strong>
          <div className="stat-foot">
            {value === undefined ? "No transactions" : "Selected period"}
          </div>
        </div>
      ))}
      <div className="stat-card">
        <div className="stat-top">
          <span>Catalogue releases</span>
          <span className="stat-icon">
            <Disc3 size={16} />
          </span>
        </div>
        <strong>{releaseCount}</strong>
        <div className="stat-foot">All time</div>
      </div>
    </div>
  );
}
