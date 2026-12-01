import { api } from "../../services/api";
export type Totals = { income: string; expenses: string; balance: string };
export type Month = Totals & { month: string };
export type Release = {
  id: number;
  title: string;
  artist: string;
  catalog_number?: string;
  created_at?: string;
  release_date?: string | null;
};
export type Order = {
  id: number;
  order_date: string;
  status: string;
  currency: string;
  contact?: number | null;
};
export type Campaign = {
  id: number;
  name: string;
  channel: string;
  start_date: string;
  end_date: string | null;
};
export async function loadDashboard(id: number, signal: AbortSignal) {
  const query = `?label=${id}`;
  const get = <T>(path: string) => api<T>(path + query, { signal });
  const timeline = await get<{
    label: number;
    date_from: string;
    date_to: string;
    currencies: Record<string, Month[]>;
  }>("/reports/financial-timeline/");
  const [summary, releases, orders, campaigns] = await Promise.all([
    api<{ label: number; currencies: Record<string, Totals> }>(
      `/reports/financial-summary/${query}&date_from=${encodeURIComponent(timeline.date_from)}&date_to=${encodeURIComponent(timeline.date_to)}`,
      { signal },
    ),
    get<Release[]>("/releases/"),
    get<Order[]>("/orders/"),
    get<Campaign[]>("/campaigns/"),
  ]);
  if (
    timeline.label !== id ||
    summary.label !== id ||
    !Array.isArray(releases) ||
    !Array.isArray(orders) ||
    !Array.isArray(campaigns)
  )
    throw new Error("Unexpected API response");
  return { timeline, summary, releases, orders, campaigns };
}
export type DashboardData = Awaited<ReturnType<typeof loadDashboard>>;
export function formatMoney(value: string | number, currency: string) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  try {
    return new Intl.NumberFormat("en-IE", {
      style: "currency",
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(n);
  } catch {
    return `${n.toFixed(2)} ${currency}`;
  }
}
