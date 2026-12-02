import type { EditSpec } from "./Editor";
import type { Release, Edition, Track } from "./api";
export function releaseForm(label: number, r?: Release): EditSpec {
  return {
    title: r ? "Edit release" : "New release",
    resource: "releases",
    id: r?.id,
    fixed: { label },
    fields: [
      {
        name: "title",
        label: "Title",
        value: r?.title ?? "",
        required: true,
        max: 350,
      },
      {
        name: "artist",
        label: "Artist",
        value: r?.artist ?? "",
        required: true,
        max: 200,
      },
      {
        name: "catalog_number",
        label: "Catalogue number",
        value: r?.catalog_number ?? "",
        required: true,
        max: 50,
      },
      {
        name: "release_date",
        label: "Release date",
        type: "date",
        value: r?.release_date ?? null,
      },
      {
        name: "description",
        label: "Description",
        type: "textarea",
        value: r?.description ?? "",
      },
    ],
  };
}
export function formatForm(
  release: number,
  currency: string,
  f?: Edition,
): EditSpec {
  return {
    title: f ? "Edit format" : "New format",
    resource: "release-formats",
    id: f?.id,
    fixed: { release },
    fields: [
      {
        name: "format_type",
        label: "Format",
        value: f?.format_type ?? "cd",
        options: ["lp", "cd", "cassette", "digital", "other"],
      },
      {
        name: "catalog_number",
        label: "Catalogue number",
        value: f?.catalog_number ?? "",
        required: true,
        max: 40,
      },
      { name: "edition", label: "Edition", value: f?.edition ?? "", max: 40 },
      {
        name: "quantity_produced",
        label: "Quantity produced",
        type: "number",
        value: f?.quantity_produced ?? 0,
        min: 0,
        required: true,
      },
      {
        name: "stock_quantity",
        label: "Stock quantity",
        type: "number",
        value: f?.stock_quantity ?? 0,
        min: 0,
        required: true,
      },
      {
        name: "price",
        label: "Sale price (order currency)",
        type: "number",
        value: f?.price ?? "0.00",
        min: 0,
        step: "0.01",
        required: true,
      },
      {
        name: "cost",
        label: "Unit cost",
        type: "number",
        value: f?.cost ?? "0.00",
        min: 0,
        step: "0.01",
        required: true,
      },
      {
        name: "cost_currency",
        label: "Cost currency",
        value: f?.cost_currency ?? currency,
        max: 3,
        required: true,
      },
      {
        name: "status",
        label: "Status",
        value: f?.status ?? "planned",
        options: ["planned", "active", "sold_out", "archived"],
      },
    ],
  };
}
export function trackForm(release: number, next: number, t?: Track): EditSpec {
  return {
    title: t ? "Edit track" : "New track",
    resource: "tracks",
    id: t?.id,
    fixed: { release },
    fields: [
      {
        name: "position",
        label: "Position",
        type: "number",
        min: 1,
        required: true,
        value: t?.position ?? next,
      },
      {
        name: "title",
        label: "Title",
        required: true,
        max: 350,
        value: t?.title ?? "",
      },
      {
        name: "duration",
        label: "Duration (HH:MM:SS, optional)",
        value: t?.duration ?? "",
      },
    ],
  };
}
