import { useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { api } from "../../services/api";
import { errorText } from "../economics/api";
export type Field = {
  key: string;
  label: string;
  type?: string;
  required?: boolean;
  max?: number;
  options?: { value: string; label: string }[];
  disabled?: boolean;
};
export const choices = (values: Record<string, string>) =>
  Object.entries(values).map(([value, label]) => ({ value, label }));
export function useRecords<T>(path: string, revision: number) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const c = new AbortController();
    setLoading(true);
    setError("");
    api<T>(path, { signal: c.signal })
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
  }, [path, revision]);
  return { data, error, loading };
}
export function Status({
  error,
  loading,
}: {
  error: string;
  loading: boolean;
}) {
  return (
    <>
      {error && (
        <p className="lm-error" role="alert">
          {error}
        </p>
      )}
      {loading && <p role="status">Loading…</p>}
    </>
  );
}
export function Editor({
  title,
  fields,
  initial,
  save,
  close,
}: {
  title: string;
  fields: Field[];
  initial: Record<string, string>;
  save: (values: Record<string, string>) => Promise<void>;
  close: () => void;
}) {
  const [values, setValues] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await save(values);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>{title}</h2>
      <form onSubmit={submit}>
        <fieldset className="lm-fields" disabled={busy}>
          {fields.map((f) => {
            const props = {
              value: values[f.key] ?? "",
              onChange: (
                e: React.ChangeEvent<
                  HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
                >,
              ) => setValues((v) => ({ ...v, [f.key]: e.target.value })),
              required: f.required,
              disabled: f.disabled,
            };
            return (
              <label key={f.key}>
                {f.label}
                {f.options ? (
                  <select {...props}>
                    <option value="">Select…</option>
                    {f.options.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                ) : f.type === "textarea" ? (
                  <textarea {...props} maxLength={f.max} />
                ) : (
                  <input
                    {...props}
                    type={f.type ?? "text"}
                    maxLength={f.max}
                    min={f.type === "number" ? 0 : undefined}
                    step={f.type === "number" ? "0.01" : undefined}
                  />
                )}
              </label>
            );
          })}
        </fieldset>
        <Status error={error} loading={false} />
        <div className="lm-actions">
          <button className="primary-button" disabled={busy}>
            {busy ? "Saving…" : "Save"}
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
    </section>
  );
}
export function Actions({
  edit,
  remove,
  children,
}: {
  edit: () => void;
  remove: () => Promise<void>;
  children?: ReactNode;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <>
      <div className="lm-actions">
        {children}
        <button className="outline-button" disabled={busy} onClick={edit}>
          Edit
        </button>
        <button
          className="outline-button lm-danger"
          disabled={busy}
          onClick={async () => {
            if (!window.confirm("Delete this record? This cannot be undone."))
              return;
            setBusy(true);
            setError("");
            try {
              await remove();
            } catch (e) {
              setError(errorText(e));
            } finally {
              setBusy(false);
            }
          }}
        >
          Delete
        </button>
      </div>
      <Status error={error} loading={false} />
    </>
  );
}
export async function saveRecord(
  path: string,
  id: number | undefined,
  body: object,
) {
   

  await api(id ? `${path}${id}/` : path, {
    method: id ? "PATCH" : "POST",
    body: JSON.stringify(body),
  });

   
}

export async function deleteRecord(path: string, id: number) {
  await api(`${path}${id}/`, { method: "DELETE" });
}
export function strings<T extends object>(record: T) {
  return Object.fromEntries(
    Object.entries(record).map(([k, v]) => [k, v == null ? "" : String(v)]),
  );
}
