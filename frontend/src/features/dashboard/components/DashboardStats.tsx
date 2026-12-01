import { ArrowUpRight, Disc3 } from "lucide-react";
import { Stat } from "../../../components/ui/Stat";
export function DashboardStats() {
  return (
    <>
      <div className="stats-grid">
        <Stat
          label="Total revenue"
          value="€84,260"
          delta="+12.8%"
          up
          icon={<ArrowUpRight size={16} />}
        />
        <Stat
          label="Total costs"
          value="€39,840"
          delta="+5.2%"
          up={false}
          icon={<ArrowUpRight size={16} />}
        />
        <Stat
          label="Net profit"
          value="€44,420"
          delta="+18.4%"
          up
          icon={<ArrowUpRight size={16} />}
        />
        <Stat
          label="Active releases"
          value="24"
          delta="+3 this year"
          up
          icon={<Disc3 size={16} />}
        />
      </div>
    </>
  );
}
