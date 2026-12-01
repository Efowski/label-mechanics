import { useLabel } from "../../hooks/useLabel";

export function LabelSelector() {
  const { labels, activeLabel, status, selectLabel } = useLabel();
  return (
    <select
      className="label-selector"
      aria-label="Active record label"
      title={activeLabel?.name ?? "Active record label"}
      value={activeLabel?.id ?? ""}
      disabled={status !== "ready" || labels.length < 2}
      onChange={(event) => selectLabel(Number(event.target.value))}
    >
      {!activeLabel && (
        <option value="">
          {status === "loading"
            ? "Loading labels…"
            : status === "error"
              ? "Labels unavailable"
              : "No labels"}
        </option>
      )}
      {labels.map((label) => (
        <option key={label.id} value={label.id}>
          {label.name}
        </option>
      ))}
    </select>
  );
}
