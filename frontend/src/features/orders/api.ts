import { api } from "../../services/api";
import type { Release, Edition } from "../releases/api";
export type Status =
  "draft" | "pending" | "paid" | "shipped" | "completed" | "cancelled";
export type Order = {
  id: number;
  label: number;
  contact: number | null;
  sales_channel: number | null;
  order_date: string;
  currency: string;
  status: Status;
  notes: string;
  external_id: string | null;
};
export type Item = {
  id: number;
  order: number;
  release_format: number | null;
  product_name: string;
  quantity: number;
  unit_price: string;
};
export type Contact = { id: number; name: string };
export type Channel = { id: number; name: string; label: number };
export const transitions: Record<Status, Status[]> = {
  draft: ["pending", "cancelled"],
  pending: ["paid", "cancelled"],
  paid: ["shipped"],
  shipped: ["completed"],
  completed: [],
  cancelled: [],
};
export const editable = (o: Order) =>
  o.status === "draft" || o.status === "pending";
export const channelTypes = ["direct", "bandcamp", "shopify", "other"];
export async function workspace(label: number, signal: AbortSignal) {
  const q = `?label=${label}`;
  const opts = { signal };
  const [orders, contacts, channels, releases, formats] = await Promise.all([
    api<Order[]>(`/orders/${q}`, opts),
    api<Contact[]>(`/contacts/${q}`, opts),
    api<Channel[]>(`/sales-channels/${q}`, opts),
    api<Release[]>(`/releases/${q}`, opts),
    api<Edition[]>(`/release-formats/${q}`, opts),
  ]);
  return { orders, contacts, channels, releases, formats };
}
export type WorkspaceData = Awaited<ReturnType<typeof workspace>>;
export const itemsFor = (id: number, signal: AbortSignal) =>
  api<Item[]>(`/order-items/?order=${id}`, { signal });
export function save<T>(
  resource: string,
  id: number | undefined,
  data: Record<string, unknown>,
) {
  return api<T>(`/${resource}/${id === undefined ? "" : `${id}/`}`, {
    method: id === undefined ? "POST" : "PATCH",
    body: JSON.stringify(data),
  });
}
export const remove = (resource: string, id: number) =>
  api<void>(`/${resource}/${id}/`, { method: "DELETE" });
export function cents(price: string) {
  const negative = price.startsWith("-");
  const [whole, fraction = ""] = price.replace(/^-/, "").split(".");
  const value =
    BigInt(whole) * BigInt(100) + BigInt((fraction + "00").slice(0, 2));
  return negative ? -value : value;
}
export function total(items: Item[]) {
  return items.reduce(
    (sum, i) => sum + cents(i.unit_price) * BigInt(i.quantity),
    BigInt(0),
  );
}
export function money(value: bigint, currency: string) {
  const abs = value < BigInt(0) ? -value : value;
  return `${value < BigInt(0) ? "-" : ""}${abs / BigInt(100)}.${String(abs % BigInt(100)).padStart(2, "0")} ${currency}`;
}
export function productName(data: WorkspaceData, id: number | null) {
  const f = data.formats.find((x) => x.id === id);
  const r = data.releases.find((x) => x.id === f?.release);
  return f
    ? `${r?.artist ?? ""} – ${r?.title ?? ""} · ${f.format_type.toUpperCase()} · ${f.catalog_number}${f.edition ? " · " + f.edition : ""}`
    : "Unassigned format";
}
