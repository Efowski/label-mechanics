import { api, ApiError } from "../../services/api";
export type Release = {
  id: number;
  label: number;
  title: string;
  artist: string;
  catalog_number: string;
  release_date: string | null;
  description: string;
};
export type Edition = {
  id: number;
  release: number;
  format_type: string;
  catalog_number: string;
  edition: string;
  quantity_produced: number;
  stock_quantity: number;
  price: string;
  cost: string;
  cost_currency: string;
  status: string;
};
export type Track = {
  id: number;
  release: number;
  title: string;
  position: number;
  duration: string | null;
};
export const catalogue = {
  list: (label: number, signal: AbortSignal) =>
    api<Release[]>(`/releases/?label=${label}`, { signal }),
  formats: (id: number, signal: AbortSignal) =>
    api<Edition[]>(`/release-formats/?release=${id}`, { signal }),
  tracks: (id: number, signal: AbortSignal) =>
    api<Track[]>(`/tracks/?release=${id}`, { signal }),
  economics: (id: number, signal: AbortSignal) =>
    api<unknown>(`/economics/releases/${id}/summary/`, { signal }),
  save: (
    resource: string,
    id: number | undefined,
    data: Record<string, unknown>,
  ) =>
    api(`/${resource}/${id === undefined ? "" : `${id}/`}`, {
      method: id === undefined ? "POST" : "PATCH",
      body: JSON.stringify(data),
    }),
  remove: (resource: string, id: number) =>
    api(`/${resource}/${id}/`, { method: "DELETE" }),
};
export function errorText(error: unknown): string {
  if (
    error instanceof ApiError &&
    error.details &&
    typeof error.details === "object"
  )
    return Object.entries(error.details)
      .map(
        ([key, value]) =>
          `${key === "detail" ? "" : key + ": "}${Array.isArray(value) ? value.join(", ") : String(value)}`,
      )
      .join(" · ");
  return error instanceof Error
    ? error.message
    : "Request failed. Please try again.";
}
