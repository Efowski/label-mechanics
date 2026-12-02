import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useLabel } from "../../hooks/useLabel";
import { catalogue, errorText } from "./api";
import type { Release, Edition, Track } from "./api";
import { Editor } from "./Editor";
import type { EditSpec } from "./Editor";
import { releaseForm, formatForm, trackForm } from "./forms";
import "./releases.css";
function useLoad<T>(
  loader: (signal: AbortSignal) => Promise<T>,
  revision: number,
) {
  const [state, setState] = useState<{
    data?: T;
    error?: string;
  }>({});
  useEffect(() => {
    const c = new AbortController();
    setState({});
    loader(c.signal).then(
      (data) => {
        if (!c.signal.aborted) setState({ data });
      },
      (e) => {
        if (!c.signal.aborted) setState({ error: errorText(e) });
      },
    );
    return () => c.abort();
  }, [revision]);
  return state;
}
export function ReleasesPage() {
  const { activeLabel } = useLabel();
  return activeLabel ? (
    <Workspace
      key={activeLabel.id}
      label={activeLabel.id}
      currency={activeLabel.currency}
    />
  ) : null;
}
function Workspace({ label, currency }: { label: number; currency: string }) {
  const [revision, setRevision] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [query, setQuery] = useState("");
  const [edit, setEdit] = useState<EditSpec | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const result = useLoad((s) => catalogue.list(label, s), revision);
  const release = result.data?.find((r) => r.id === selected);
  function refresh() {
    setEdit(null);
    setRevision((n) => n + 1);
  }
  async function remove(r: Release) {
    if (
      busy ||
      !window.confirm(`Delete ${r.title} and its formats and tracks?`)
    )
      return;
    setBusy(true);
    setError("");
    try {
      await catalogue.remove("releases", r.id);
      setSelected(null);
      refresh();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="lm-catalogue">
      <div className="page-heading">
        <div>
          <div className="eyebrow">CATALOGUE</div>
          <h1>
            Releases<span className="heading-period">.</span>
          </h1>
          <p>Manage your catalogue, editions and tracklists.</p>
        </div>
        <button
          className="primary-button"
          disabled={busy || !!edit}
          onClick={() => setEdit(releaseForm(label))}
        >
          + New release
        </button>
      </div>
      {error && (
        <p role="alert" className="lm-error">
          {error}
        </p>
      )}
      {edit && (
        <Editor
          key={`${edit.resource}-${edit.id}`}
          spec={edit}
          close={() => setEdit(null)}
          done={refresh}
        />
      )}{" "}
      {result.error ? (
        <Failure error={result.error} retry={refresh} />
      ) : !result.data ? (
        <p role="status">Loading catalogue…</p>
      ) : release ? (
        <>
          <div className="lm-toolbar">
            <button
              className="outline-button"
              onClick={() => {
                setSelected(null);
                setEdit(null);
                setError("");
              }}
            >
              ← Catalogue
            </button>
            <div className="lm-actions">
              <button
                className="outline-button"
                disabled={busy || !!edit}
                onClick={() => setEdit(releaseForm(label, release))}
              >
                Edit release
              </button>
              <button
                className="outline-button lm-danger"
                disabled={busy || !!edit}
                onClick={() => void remove(release)}
              >
                Delete release
              </button>
            </div>
          </div>
          <Detail key={release.id} release={release} currency={currency} />
        </>
      ) : (
        <section className="panel">
          <div className="lm-toolbar">
            <h2>Catalogue ({result.data.length})</h2>
            <input
              aria-label="Search catalogue"
              placeholder="Artist, title, catalogue no…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Artist / Title</th>
                  <th>Catalogue no.</th>
                  <th>Release date</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {result.data
                  .filter((r) =>
                    `${r.artist} ${r.title} ${r.catalog_number}`
                      .toLowerCase()
                      .includes(query.toLowerCase()),
                  )
                  .map((r) => (
                    <tr key={r.id}>
                      <td>
                        <strong>{r.title}</strong>
                        <small>{r.artist}</small>
                      </td>
                      <td>{r.catalog_number}</td>
                      <td>{r.release_date ?? "—"}</td>
                      <td>
                        <button
                          className="outline-button"
                          onClick={() => {
                            setSelected(r.id);
                            setEdit(null);
                            setError("");
                          }}
                        >
                          Open
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          {!result.data.length ? (
            <p>No releases yet. Add your first release.</p>
          ) : !result.data.some((r) =>
              `${r.artist} ${r.title} ${r.catalog_number}`
                .toLowerCase()
                .includes(query.toLowerCase()),
            ) ? (
            <p>No matching releases.</p>
          ) : null}
        </section>
      )}
    </div>
  );
}
function Failure({ error, retry }: { error: string; retry: () => void }) {
  return (
    <div role="alert" className="lm-error">
      {error}{" "}
      <button className="outline-button" onClick={retry}>
        Retry
      </button>
    </div>
  );
}
function Detail({ release, currency }: { release: Release; currency: string }) {
  const [tab, setTab] = useState("Overview");
  return (
    <section className="panel">
      <h2>
        {release.artist} — {release.title}
      </h2>
      <p>
        {release.catalog_number} · {release.release_date ?? "Date not set"}
      </p>
      <div className="lm-tabs">
        {["Overview", "Formats", "Tracks", "Economics"].map((t) => (
          <button
            key={t}
            className={t === tab ? "primary-button" : "outline-button"}
            aria-pressed={t === tab}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "Overview" ? (
        <p className="lm-description">
          {release.description || "No description."}
        </p>
      ) : tab === "Formats" ? (
        <Formats release={release.id} currency={currency} />
      ) : tab === "Tracks" ? (
        <Tracks release={release.id} />
      ) : (
        <Economics release={release.id} />
      )}
    </section>
  );
}
function Items<
  T extends {
    id: number;
  },
>({
  load,
  resource,
  heading,
  form,
  columns,
  row,
}: {
  load: (s: AbortSignal) => Promise<T[]>;
  resource: string;
  heading: string;
  form: (item?: T, items?: T[]) => EditSpec;
  columns: string[];
  row: (item: T) => ReactNode;
}) {
  const [rev, setRev] = useState(0);
  const [edit, setEdit] = useState<EditSpec | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const result = useLoad(load, rev);
  function refresh() {
    setEdit(null);
    setRev((n) => n + 1);
  }
  async function remove(item: T) {
    if (busy || !window.confirm("Delete this item?")) return;
    setBusy(true);
    setError("");
    try {
      await catalogue.remove(resource, item.id);
      refresh();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="lm-toolbar">
        <h3>{heading}</h3>
        <button
          className="primary-button"
          disabled={busy || !!edit || !result.data}
          onClick={() => setEdit(form(undefined, result.data))}
        >
          + Add
        </button>
      </div>
      {edit && (
        <Editor spec={edit} close={() => setEdit(null)} done={refresh} />
      )}{" "}
      {error && (
        <p role="alert" className="lm-error">
          {error}
        </p>
      )}
      {result.error ? (
        <Failure error={result.error} retry={refresh} />
      ) : !result.data ? (
        <p role="status">Loading…</p>
      ) : (
        <>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  {columns.map((c) => (
                    <th key={c}>{c}</th>
                  ))}
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {result.data.map((item) => (
                  <tr key={item.id}>
                    {row(item)}
                    <td>
                      <div className="lm-actions">
                        <button
                          className="outline-button"
                          disabled={busy || !!edit}
                          onClick={() => setEdit(form(item))}
                        >
                          Edit
                        </button>
                        <button
                          className="outline-button lm-danger"
                          disabled={busy || !!edit}
                          onClick={() => void remove(item)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!result.data.length && <p>No items yet.</p>}
        </>
      )}
    </>
  );
}
function Formats({ release, currency }: { release: number; currency: string }) {
  return (
    <Items<Edition>
      load={(s) => catalogue.formats(release, s)}
      resource="release-formats"
      heading="Formats & inventory"
      form={(f) => formatForm(release, currency, f)}
      columns={[
        "Format / Edition",
        "Catalogue no.",
        "Produced",
        "Stock",
        "Price",
        "Unit cost",
        "Status",
      ]}
      row={(f) => (
        <>
          <td>
            <strong>{f.format_type.toUpperCase()}</strong>
            <small>{f.edition}</small>
          </td>
          <td>{f.catalog_number}</td>
          <td>{f.quantity_produced}</td>
          <td>{f.stock_quantity}</td>
          <td>{f.price}</td>
          <td>
            {f.cost} {f.cost_currency}
          </td>
          <td>{f.status.replace(/_/g, " ")}</td>
        </>
      )}
    />
  );
}
function Tracks({ release }: { release: number }) {
  return (
    <Items<Track>
      load={(s) => catalogue.tracks(release, s)}
      resource="tracks"
      heading="Tracklist"
      form={(t, items) =>
        trackForm(
          release,
          Math.max(0, ...(items ?? []).map((x) => x.position)) + 1,
          t,
        )
      }
      columns={["#", "Title", "Duration"]}
      row={(t) => (
        <>
          <td>{t.position}</td>
          <td>{t.title}</td>
          <td>{t.duration ?? "—"}</td>
        </>
      )}
    />
  );
}
function Economics({ release }: { release: number }) {
  const [rev, setRev] = useState(0);
  const result = useLoad((s) => catalogue.economics(release, s), rev);
  return (
    <>
      <h3>Release economics</h3>
      <p>Reported by the backend. Currency totals are not combined.</p>
      {result.error ? (
        <Failure error={result.error} retry={() => setRev((n) => n + 1)} />
      ) : result.data === undefined ? (
        <p role="status">Loading report…</p>
      ) : (
        <Report value={result.data} />
      )}
    </>
  );
}
function Report({ value }: { value: unknown }) {
  if (value === null || typeof value !== "object")
    return <span>{String(value ?? "—")}</span>;
  const entries = Object.entries(value);
  return entries.length ? (
    <dl className="lm-report">
      {entries.map(([key, v]) => (
        <div key={key}>
          <dt>{key.replace(/_/g, " ")}</dt>
          <dd>
            <Report value={v} />
          </dd>
        </div>
      ))}
    </dl>
  ) : (
    <span>No data</span>
  );
}
