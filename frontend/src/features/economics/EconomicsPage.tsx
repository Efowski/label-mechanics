import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useLabel } from "../../hooks/useLabel";
import { api } from "../../services/api";
import { formatMoney } from "../dashboard/data";
import { DashboardCharts } from "../dashboard/components/DashboardCharts";
import { categories, query, listOptions, overview, errorText } from "./api";
import type { Entry, Option, Report } from "./api";
import "../releases/releases.css";
import "./economics.css";
const blankFilters = {
  transaction_type: "",
  category: "",
  currency: "",
  release: "",
  campaign: "",
  order: "",
  date_from: "",
  date_to: "",
};
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
function Options({ items }: { items: Option[] }) {
  return (
    <>
      {items.map((o) => (
        <option key={o.id} value={o.id}>
          {o.title
            ? `${o.artist ?? ""} — ${o.title}`
            : (o.name ?? `#${o.id} · ${o.order_date ?? ""}`)}
        </option>
      ))}
    </>
  );
}
function Choices({ items }: { items: string[] }) {
  return (
    <>
      {items.map((v) => (
        <option key={v} value={v}>
          {v}
        </option>
      ))}
    </>
  );
}
function useLoad<T>(
  load: (signal: AbortSignal) => Promise<T>,
  deps: unknown[],
) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const c = new AbortController();
    setData(null);
    setError("");
    setLoading(true);
    load(c.signal)
      .then(
        (v) => {
          if (!c.signal.aborted) setData(v);
        },
        (e) => {
          if (!c.signal.aborted) setError(errorText(e));
        },
      )
      .finally(() => {
        if (!c.signal.aborted) setLoading(false);
      });
    return () => c.abort();
  }, deps);
  return { data, error, loading };
}
function Status({ error, loading }: { error: string; loading: boolean }) {
  return (
    <>
      {error && (
        <p role="alert" className="lm-error">
          {error}
        </p>
      )}
      {loading && <p role="status">Loading…</p>}
    </>
  );
}
export function EconomicsPage() {
  const { activeLabel } = useLabel();
  const [tab, setTab] = useState("Financial Overview");
  if (!activeLabel) return null;
  return (
    <div className="lm-catalogue lm-economics">
      <div className="page-heading">
        <h1>Economics</h1>
        <p>
          Financial performance and release profitability · {activeLabel.name}
        </p>
      </div>
      <div className="lm-tabs">
        {["Financial Overview", "Transactions", "Release Profitability"].map(
          (t) => (
            <button
              key={t}
              className={tab === t ? "primary-button" : "outline-button"}
              aria-pressed={tab === t}
              onClick={() => setTab(t)}
            >
              {t}
            </button>
          ),
        )}
      </div>
      {tab === "Financial Overview" ? (
        <Overview label={activeLabel.id} currency={activeLabel.currency} />
      ) : tab === "Transactions" ? (
        <Transactions label={activeLabel.id} currency={activeLabel.currency} />
      ) : (
        <Profitability label={activeLabel.id} />
      )}
    </div>
  );
}
function Overview({ label, currency }: { label: number; currency: string }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [range, setRange] = useState({ date_from: "", date_to: "" });
  const [selected, setSelected] = useState(currency);
  const [revision, reload] = useState(0);
  const { data, error, loading } = useLoad(
    (s) => overview(label, range, s),
    [label, range, revision],
  );
  const currencies = Object.keys(data?.summary.currencies ?? {});
  const current = currencies.includes(selected)
    ? selected
    : (currencies[0] ?? currency);
  const totals = data?.summary.currencies[current];
  return (
    <>
      <section className="panel">
        <h2>Cash flow</h2>
        <p>Recorded transactions only. Currencies are never combined.</p>
        <form
          className="lm-fields"
          onSubmit={(e) => {
            e.preventDefault();
            setRange({ date_from: from, date_to: to });
          }}
        >
          <label>
            From
            <input
              type="date"
              value={from}
              onChange={(e) => setFrom(e.target.value)}
            />
          </label>
          <label>
            To
            <input
              type="date"
              value={to}
              onChange={(e) => setTo(e.target.value)}
            />
          </label>
          <div className="lm-actions">
            <button className="primary-button">Apply dates</button>
            <button
              type="button"
              className="outline-button"
              onClick={() => {
                setFrom("");
                setTo("");
                setRange({ date_from: "", date_to: "" });
              }}
            >
              Last 12 months
            </button>
            <button
              type="button"
              className="outline-button"
              onClick={() => reload((v) => v + 1)}
            >
              Refresh
            </button>
          </div>
        </form>
        <Status error={error} loading={loading} />
        {data && (
          <>
            <p>
              {data.timeline.date_from} — {data.timeline.date_to}
            </p>
            <label>
              Currency{" "}
              <select
                value={current}
                onChange={(e) => setSelected(e.target.value)}
              >
                <Choices items={currencies.length ? currencies : [currency]} />
              </select>
            </label>
            <div className="econ-metrics">
              {(["income", "expenses", "balance"] as const).map((k) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>{formatMoney(totals?.[k] ?? "0", current)}</strong>
                </div>
              ))}
            </div>
            {!currencies.length && <p>No transactions in this period.</p>}
          </>
        )}
      </section>
      {data && (
        <DashboardCharts
          months={data.timeline.currencies[current] ?? []}
          currency={current}
        />
      )}
    </>
  );
}
function Transactions({
  label,
  currency,
}: {
  label: number;
  currency: string;
}) {
  const [filters, setFilters] = useState(blankFilters);
  const [applied, setApplied] = useState(blankFilters);
  const [revision, reload] = useState(0);
  const [editing, setEditing] = useState<Entry | null | undefined>(undefined);
  const [busy, setBusy] = useState(false);
  const [mutationError, setMutationError] = useState("");
  const opts = useLoad((s) => listOptions(label, s), [label, revision]);
  const rows = useLoad(
    (s) =>
      api<Entry[]>(`/transactions/${query(label, applied)}`, { signal: s }),
    [label, applied, revision],
  );
  const [releases, campaigns, orders] = opts.data ?? [[], [], []];
  async function remove(row: Entry) {
    if (row.is_order_sale || !window.confirm(`Delete transaction #${row.id}?`))
      return;
    setBusy(true);
    setMutationError("");
    try {
      await api(`/transactions/${row.id}/`, { method: "DELETE" });
      reload((v) => v + 1);
    } catch (e) {
      setMutationError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <div className="lm-toolbar">
        <h2>Transactions</h2>
        <button
          className="primary-button"
          disabled={busy || !opts.data || editing !== undefined}
          onClick={() => setEditing(null)}
        >
          Add transaction
        </button>
      </div>
      <Status error={opts.error} loading={opts.loading} />
      <form
        className="lm-fields"
        onSubmit={(e) => {
          e.preventDefault();
          setApplied({ ...filters });
        }}
      >
        {Object.entries(filters).map(([k, v]) => (
          <label key={k}>
            {k.replace(/_/g, " ")}
            {k === "currency" || k.startsWith("date_") ? (
              <input
                type={k === "currency" ? "text" : "date"}
                value={v}
                maxLength={k === "currency" ? 3 : undefined}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, [k]: e.target.value }))
                }
              />
            ) : (
              <select
                value={v}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, [k]: e.target.value }))
                }
              >
                <option value="">All</option>
                {k === "release" ? (
                  <Options items={releases} />
                ) : k === "campaign" ? (
                  <Options items={campaigns} />
                ) : k === "order" ? (
                  <Options items={orders} />
                ) : (
                  <Choices
                    items={
                      k === "category" ? categories : ["income", "expense"]
                    }
                  />
                )}
              </select>
            )}
          </label>
        ))}
        <div className="lm-actions">
          <button className="primary-button">Apply filters</button>
          <button
            type="button"
            className="outline-button"
            onClick={() => {
              setFilters(blankFilters);
              setApplied({ ...blankFilters });
            }}
          >
            Reset
          </button>
          <button
            type="button"
            className="outline-button"
            onClick={() => reload((v) => v + 1)}
          >
            Refresh
          </button>
        </div>
      </form>
      {editing !== undefined && opts.data && (
        <Editor
          key={editing?.id ?? "new"}
          label={label}
          currency={currency}
          entry={editing}
          releases={releases}
          campaigns={campaigns}
          orders={orders}
          close={() => setEditing(undefined)}
          saved={() => {
            setEditing(undefined);
            reload((v) => v + 1);
          }}
        />
      )}
      <Status error={rows.error || mutationError} loading={rows.loading} />
      {rows.data && (
        <div className="lm-scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Date",
                  "Description",
                  "Category",
                  "Amount",
                  "Release",
                  "Campaign",
                  "Order",
                  "Actions",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.data.map((r) => (
                <tr key={r.id}>
                  <td>{r.date}</td>
                  <td>
                    {r.description || "—"}
                    <small>
                      {r.is_order_sale
                        ? "Automatic · locked"
                        : r.source || "Manual"}
                    </small>
                  </td>
                  <td>{r.category}</td>
                  <td
                    className={
                      r.transaction_type === "income" ? "econ-income" : ""
                    }
                  >
                    {r.transaction_type === "expense" ? "−" : "+"}
                    {formatMoney(r.amount, r.currency)}{" "}
                    <small>{r.currency}</small>
                  </td>
                  <td>
                    {releases.find((o) => o.id === r.release)?.title ??
                      r.release ??
                      "—"}
                  </td>
                  <td>
                    {campaigns.find((o) => o.id === r.campaign)?.name ??
                      r.campaign ??
                      "—"}
                  </td>
                  <td>{r.order ?? "—"}</td>
                  <td>
                    {r.is_order_sale ? (
                      "Read only"
                    ) : (
                      <div className="lm-actions">
                        <button
                          className="outline-button"
                          disabled={busy || !opts.data || editing !== undefined}
                          onClick={() => setEditing(r)}
                        >
                          Edit
                        </button>
                        <button
                          className="outline-button lm-danger"
                          disabled={busy || editing !== undefined}
                          onClick={() => void remove(r)}
                        >
                          Delete
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!rows.data.length && <p>No matching transactions.</p>}
        </div>
      )}
    </section>
  );
}
function Editor({
  label,
  currency,
  entry,
  releases,
  campaigns,
  orders,
  close,
  saved,
}: {
  label: number;
  currency: string;
  entry: Entry | null;
  releases: Option[];
  campaigns: Option[];
  orders: Option[];
  close: () => void;
  saved: () => void;
}) {
  const [form, setForm] = useState({
    transaction_type: entry?.transaction_type ?? "expense",
    category: entry?.category ?? "other",
    amount: entry?.amount ?? "",
    currency: entry?.currency ?? currency,
    date: entry?.date ?? today(),
    description: entry?.description ?? "",
    release: String(entry?.release ?? ""),
    campaign: String(entry?.campaign ?? ""),
    order: String(entry?.order ?? ""),
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const reserved =
    form.order &&
    form.transaction_type === "income" &&
    form.category === "sales";
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy || reserved) return;
    setBusy(true);
    setError("");
    try {
      await api(entry ? `/transactions/${entry.id}/` : "/transactions/", {
        method: entry ? "PATCH" : "POST",
        body: JSON.stringify({
          ...form,
          label,
          currency: form.currency.trim().toUpperCase(),
          release: form.release ? Number(form.release) : null,
          campaign: form.campaign ? Number(form.campaign) : null,
          order: form.order ? Number(form.order) : null,
        }),
      });
      saved();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="econ-editor" onSubmit={submit}>
      <h3>{entry ? "Edit transaction" : "New transaction"}</h3>
      <fieldset className="lm-fields" disabled={busy}>
        {Object.entries(form).map(([k, v]) => (
          <label key={k}>
            {k.replace(/_/g, " ")}
            {[
              "transaction_type",
              "category",
              "release",
              "campaign",
              "order",
            ].includes(k) ? (
              <select
                value={v}
                onChange={(e) =>
                  setForm((p) => ({
                    ...p,
                    [k]: e.target.value,
                    ...(k === "release" ? { campaign: "" } : {}),
                  }))
                }
              >
                {["release", "campaign", "order"].includes(k) && (
                  <option value="">None</option>
                )}
                {k === "release" ? (
                  <Options items={releases} />
                ) : k === "campaign" ? (
                  <Options
                    items={campaigns.filter(
                      (c) =>
                        !form.release || String(c.release) === form.release,
                    )}
                  />
                ) : k === "order" ? (
                  <Options items={orders} />
                ) : (
                  <Choices
                    items={
                      k === "category" ? categories : ["expense", "income"]
                    }
                  />
                )}
              </select>
            ) : (
              <input
                value={v}
                type={
                  k === "date" ? "date" : k === "amount" ? "number" : "text"
                }
                min={k === "amount" ? "0.01" : undefined}
                max={k === "amount" ? "9999999999.99" : undefined}
                step={k === "amount" ? "0.01" : undefined}
                maxLength={
                  k === "currency" ? 3 : k === "description" ? 255 : undefined
                }
                required={k !== "description"}
                onChange={(e) =>
                  setForm((p) => ({ ...p, [k]: e.target.value }))
                }
              />
            )}
          </label>
        ))}
      </fieldset>
      {reserved && (
        <p className="lm-error">
          Order sales are recorded automatically when paid.
        </p>
      )}
      <Status error={error} loading={busy} />
      <div className="lm-actions">
        <button className="primary-button" disabled={busy || Boolean(reserved)}>
          Save
        </button>
        <button
          type="button"
          className="outline-button"
          disabled={busy}
          onClick={close}
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
function Profitability({ label }: { label: number }) {
  const [selected, setSelected] = useState("");
  const [revision, reload] = useState(0);
  const releases = useLoad(
    (s) => api<Option[]>(`/releases/${query(label)}`, { signal: s }),
    [label, revision],
  );
  return (
    <section className="panel">
      <h2>Release profitability</h2>
      <p>
        Lifetime report. Production costs come from release formats;
        manufacturing transactions are excluded here to avoid double counting.
        Record production costs on formats even if already entered as
        transactions. Cash flow is reported separately.
      </p>
      <Status error={releases.error} loading={releases.loading} />
      <div className="lm-actions">
        <label>
          Release{" "}
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            <option value="">Select release</option>
            <Options items={releases.data ?? []} />
          </select>
        </label>
        <button className="outline-button" onClick={() => reload((v) => v + 1)}>
          Refresh
        </button>
      </div>
      {selected && releases.data?.some((r) => String(r.id) === selected) && (
        <ReleaseReport key={`${selected}-${revision}`} id={selected} />
      )}
    </section>
  );
}
function ReleaseReport({ id }: { id: string }) {
  const { data, error, loading } = useLoad(
    (s) => api<Report>(`/economics/releases/${id}/summary/`, { signal: s }),
    [id],
  );
  return (
    <>
      <Status error={error} loading={loading} />
      {data && (
        <>
          <h3>{data.title}</h3>
          {Object.entries(data.profitability).map(([c, p]) => (
            <div className="econ-report" key={c}>
              <h3>{c}</h3>
              <div className="econ-metrics">
                {Object.entries(p).map(([k, v]) => (
                  <div key={k}>
                    <small>{k.replace(/_/g, " ")}</small>
                    <strong>
                      {k === "roi"
                        ? v === null
                          ? "N/A"
                          : `${v}%`
                        : formatMoney(v ?? "0", c)}
                    </strong>
                  </div>
                ))}
              </div>
              <dl>
                {(
                  [
                    ["Order sales", data.sales],
                    ["Other income", data.other_income],
                    ["Production costs", data.production_costs],
                    ["Additional expenses", data.additional_expenses],
                  ] as const
                ).map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>{formatMoney(v[c] ?? "0", c)}</dd>
                  </div>
                ))}
              </dl>
            </div>
          ))}
          {!Object.keys(data.profitability).length && (
            <p>No financial data for this release.</p>
          )}
          <h3>Production by format</h3>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Format ID</th>
                  <th>Quantity</th>
                  <th>Production cost</th>
                  <th>Unit cost</th>
                </tr>
              </thead>
              <tbody>
                {data.formats.map((f) => (
                  <tr key={f.format_id}>
                    <td>#{f.format_id}</td>
                    <td>{f.quantity_produced}</td>
                    <td>{formatMoney(f.production_cost, f.currency)}</td>
                    <td>
                      {f.unit_cost === null
                        ? "N/A"
                        : formatMoney(f.unit_cost, f.currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
