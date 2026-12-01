import { ArrowUpRight, ArrowDownRight } from "lucide-react";
import type { ReactNode } from "react";
export function Stat({
  label,
  value,
  delta,
  up,
  icon,
}: {
  label: string;
  value: string;
  delta: string;
  up: boolean;
  icon: ReactNode;
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon">{icon}</span>
      </div>
      <strong>{value}</strong>
      <div className="stat-foot">
        <span className={up ? "delta-positive" : "delta-neutral"}>
          {up ? <ArrowUpRight size={13} /> : <ArrowDownRight size={13} />}{" "}
          {delta}
        </span>
        <span>vs. previous period</span>
      </div>
    </div>
  );
}
