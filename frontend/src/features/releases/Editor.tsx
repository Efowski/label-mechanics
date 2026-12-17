import { useState } from "react";
import type { FormEvent } from "react";
import { catalogue, errorText } from "./api";
export type Field = {
  name: string;
  label: string;
  value: string | number | null;
  type?: string;
  options?: string[];
  required?: boolean;
  max?: number;
  min?: number;
  step?: string;
};
export type EditSpec = {
  title: string;
  resource: string;
  id?: number;
  fields: Field[];
  fixed: Record<string, unknown>;
};
export function Editor({
  spec,
  close,
  done,
}: {
  spec: EditSpec;
  close: () => void;
  done: () => void;
}) {
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(spec.fields.map((f) => [f.name, String(f.value ?? "")])),
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const data: Record<string, unknown> = { ...spec.fixed };
      for (const f of spec.fields) {
        const v = values[f.name];
        data[f.name] =
          f.type === "number" && f.step !== "0.01"
            ? Number(v)
            : f.type === "date" || f.name === "duration"
              ? v || null
              : v;
      }
      await catalogue.save(spec.resource, spec.id, data);
      done();
      } catch (e) {
        setError(errorText(e));
      } finally {
        setBusy(false);
}
  }
  return (
    <section className="panel lm-editor">
      <div className="lm-toolbar">
        <h2>{spec.title}</h2>
        <button className="outline-button" disabled={busy} onClick={close}>
          Cancel
        </button>
      </div>
      <form onSubmit={submit}>
        <fieldset disabled={busy} className="lm-fields">
          {spec.fields.map((f) => (
            <label key={f.name}>
              {f.label}
              {f.options ? (
                <select
                  value={values[f.name]}
                  onChange={(e) =>
                    setValues({ ...values, [f.name]: e.target.value })
                  }
                >
                  {f.options.map((o) => (
                    <option key={o} value={o}>
                      {o.replace(/_/g, " ")}
                    </option>
                  ))}
                </select>
              ) : f.type === "textarea" ? (
                <textarea
                  value={values[f.name]}
                  onChange={(e) =>
                    setValues({ ...values, [f.name]: e.target.value })
                  }
                />
              ) : (
                <input
                  type={f.type ?? "text"}
                  required={f.required}
                  maxLength={f.max}
                  min={f.min}
                  step={f.step}
                  value={values[f.name]}
                  onChange={(e) =>
                    setValues({ ...values, [f.name]: e.target.value })
                  }
                />
              )}
            </label>
          ))}
        </fieldset>
        {error && (
          <p role="alert" className="lm-error">
            {error}
          </p>
        )}
        <button className="primary-button" disabled={busy}>
          {busy ? "Saving…" : "Save"}
        </button>
      </form>
    </section>
  );
}
