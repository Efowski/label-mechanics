import { api, ApiError } from "../../services/api";
import type { Totals, Month } from "../dashboard/data";
export type Entry = {
  id: number;
  label: number;
  release: number | null;
  campaign: number | null;
  order: number | null;
  transaction_type: string;
  category: string;
  amount: string;
  currency: string;
  date: string;
  description: string;
  is_order_sale: boolean;
  source: string;
  external_id: string | null;
};
export type Option = {
  id: number;
  title?: string;
  artist?: string;
  name?: string;
  release?: number;
  order_date?: string;
};
export type Report = {
  release: number;
  title: string;
  sales: Record<string, string>;
  other_income: Record<string, string>;
  production_costs: Record<string, string>;
  additional_expenses: Record<string, string>;
  profitability: Record<
    string,
    { revenue: string; total_costs: string; profit: string; roi: string | null }
  >;
  formats: {
    format_id: number;
    quantity_produced: number;
    production_cost: string;
    currency: string;
    unit_cost: string | null;
  }[];
};
export const categories = [
  "release",
  "manufacturing",
  "shipping",
  "promotion",
  "sales",
  "distribution",
  "equipment",
  "other",
];
export function query(label: number, filters: Record<string, string> = {}) {
  const q = new URLSearchParams({ label: String(label) });
  Object.entries(filters).forEach(([k, v]) => {
    if (v) q.set(k, v);
  });
  return "?" + q.toString();
}
export function listOptions(label: number, signal: AbortSignal) {
  return Promise.all(
    ["releases", "campaigns", "orders"].map((p) =>
      api<Option[]>(`/${p}/${query(label)}`, { signal }),
    ),
  );
}
export async function overview(
  label: number,
  filters: Record<string, string>,
  signal: AbortSignal,
) {
  const timeline = await api<{
    date_from: string;
    date_to: string;
    currencies: Record<string, Month[]>;
  }>(`/reports/financial-timeline/${query(label, filters)}`, { signal });
  const summary = await api<{ currencies: Record<string, Totals> }>(
    `/reports/financial-summary/${query(label, { date_from: timeline.date_from, date_to: timeline.date_to })}`,
    { signal },
  );
  return { timeline, summary };
}
export function errorText(e: unknown) {
  return e instanceof ApiError
    ? JSON.stringify(e.details)
    : e instanceof Error
      ? e.message
      : "Request failed";
}
