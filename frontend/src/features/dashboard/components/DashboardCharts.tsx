import { MoreHorizontal } from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { trends, formatData } from "../demoData";
import { money } from "../../../utils/money";
export function DashboardCharts() {
  return (
    <>
      <div className="chart-grid">
        <section className="panel trend-panel">
          <div className="panel-head">
            <div>
              <h2>Financial performance</h2>
              <p>Revenue and costs over time</p>
            </div>
            <div className="legend">
              <span>
                <i className="legend-dot revenue" />
                Revenue
              </span>
              <span>
                <i className="legend-dot costs" />
                Costs
              </span>
            </div>
          </div>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={trends}
                margin={{ top: 10, right: 8, left: -20, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="revGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#7f9ee6" stopOpacity={0.2} />
                    <stop offset="100%" stopColor="#7f9ee6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid
                  vertical={false}
                  stroke="#eceef1"
                  strokeDasharray="3 5"
                />
                <XAxis
                  dataKey="month"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: "#9a9da5", fontSize: 11 }}
                  dy={12}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: "#9a9da5", fontSize: 11 }}
                  tickFormatter={(v) => `${v / 1000}k`}
                />
                <Tooltip
                  formatter={(value) => money(Number(value))}
                  contentStyle={{
                    border: "1px solid #e9e9eb",
                    borderRadius: 10,
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#5076c8"
                  strokeWidth={2.5}
                  fill="url(#revGradient)"
                />
                <Area
                  type="monotone"
                  dataKey="costs"
                  stroke="#24262c"
                  strokeWidth={2}
                  fill="transparent"
                  strokeDasharray="5 4"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
        <section className="panel format-panel">
          <div className="panel-head">
            <div>
              <h2>Revenue by format</h2>
              <p>Sales distribution</p>
            </div>
            <button
              disabled
              className="more-button"
              aria-label="More information"
            >
              <MoreHorizontal size={19} />
            </button>
          </div>
          <div className="donut-wrap">
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie
                  data={formatData}
                  cx="50%"
                  cy="50%"
                  innerRadius={58}
                  outerRadius={78}
                  paddingAngle={3}
                  dataKey="value"
                  stroke="none"
                >
                  {formatData.map((f) => (
                    <Cell key={f.name} fill={f.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => `${value}%`} />
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-center">
              <strong>100%</strong>
              <small>Sales</small>
            </div>
          </div>
          <div className="format-list">
            {formatData.map((f) => (
              <div key={f.name}>
                <span>
                  <i style={{ background: f.color }} />
                  {f.name}
                </span>
                <strong>{f.value}%</strong>
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
