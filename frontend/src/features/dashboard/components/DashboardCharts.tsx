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
import { formatMoney, type Month } from "../data";

export function DashboardCharts({
  months,
  currency,
}: {
  months: Month[];
  currency: string;
}) {
  const trends = months.map((m) => ({
    month: m.month,
    revenue: Number(m.income),
    costs: Number(m.expenses),
    balance: Number(m.balance),
  }));
  const income = trends.reduce((sum, m) => sum + m.revenue, 0);
  const expenses = trends.reduce((sum, m) => sum + m.costs, 0);
  const formatData = [
    { name: "Income", value: income, color: "#5076c8" },
    { name: "Expenses", value: expenses, color: "#24262c" },
  ];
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
          {months.length === 0 ? (
            <p className="dashboard-empty">
              No financial transactions in this period.
            </p>
          ) : (
            <div className="chart-wrap">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={trends}
                  margin={{ top: 10, right: 8, left: -20, bottom: 0 }}
                >
                  <defs>
                    <linearGradient
                      id="revGradient"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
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
                    tickFormatter={(v) => String(v)}
                  />
                  <Tooltip
                    formatter={(value) => formatMoney(Number(value), currency)}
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
          )}
        </section>
        <section className="panel format-panel">
          <div className="panel-head">
            <div>
              <h2>Income & expenses</h2>
              <p>Cash flow composition</p>
            </div>
          </div>
          {income >= 0 && expenses >= 0 && income + expenses > 0 ? (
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
                  <Tooltip
                    formatter={(value) => formatMoney(Number(value), currency)}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="donut-center">
                <strong>{currency}</strong>
                <small>Cash flow</small>
              </div>
            </div>
          ) : (
            <p className="dashboard-empty">
              No positive cash flow composition to display.
            </p>
          )}
          <div className="format-list">
            {formatData.map((f) => (
              <div key={f.name}>
                <span>
                  <i style={{ background: f.color }} />
                  {f.name}
                </span>
                <strong>
                  {months.length ? formatMoney(f.value, currency) : "—"}
                </strong>
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
