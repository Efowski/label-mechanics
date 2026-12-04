import { useEffect, useState, useRef } from "react";
import type { FormEvent, ReactNode } from "react";
import { useLabel } from "../../hooks/useLabel";
import { errorText } from "../releases/api";
import "../releases/releases.css";
import "./orders.css";
import {
  workspace,
  itemsFor,
  save,
  remove,
  editable,
  transitions,
  channelTypes,
  productName,
  total,
  money,
  cents,
} from "./api";
import type { Order, Item, Status, WorkspaceData, Channel } from "./api";
function useLoad<T>(loader: (s: AbortSignal) => Promise<T>, revision: number) {
  const [state, setState] = useState<{ data?: T; error?: string }>({});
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
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
function ErrorMessage({ error }: { error?: string }) {
  return error ? (
    <p className="lm-error" role="alert">
      {error}
    </p>
  ) : null;
}
function Button({
  children,
  onClick,
  disabled = false,
  primary = false,
}: {
  children: ReactNode;
  onClick: () => void;
  disabled?: boolean;
  primary?: boolean;
}) {
  return (
    <button
      type="button"
      className={primary ? "primary-button" : "outline-button"}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
function Editor({
  title,
  children,
  submit,
  close,
}: {
  title: string;
  children: ReactNode;
  submit: () => Promise<void>;
  close: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lock = useRef(false);
  async function run(e: FormEvent) {
    e.preventDefault();
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await submit();
    } catch (e) {
      setError(errorText(e));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <div className="lm-toolbar">
        <h2>{title}</h2>
        <Button disabled={busy} onClick={close}>
          Cancel
        </Button>
      </div>
      <form onSubmit={run}>
        <fieldset className="lm-fields" disabled={busy}>
          {children}
        </fieldset>
        <ErrorMessage error={error} />
        <button className="primary-button" disabled={busy}>
          {busy ? "Saving…" : "Save"}
        </button>
      </form>
    </section>
  );
}
function OrderEditor({
  order,
  label,
  currency,
  data,
  done,
  close,
}: {
  order?: Order;
  label: number;
  currency: string;
  data: WorkspaceData;
  done: (o: Order) => void;
  close: () => void;
}) {
  const [date, setDate] = useState(order?.order_date ?? today());
  const [cur, setCur] = useState(order?.currency ?? currency);
  const [contact, setContact] = useState(String(order?.contact ?? ""));
  const [channel, setChannel] = useState(String(order?.sales_channel ?? ""));
  const [notes, setNotes] = useState(order?.notes ?? "");
  const [external, setExternal] = useState(order?.external_id ?? "");
  return (
    <Editor
      title={order ? "Edit order" : "New order"}
      close={close}
      submit={async () => {
        const payload = {
          order_date: date,
          currency: cur.trim().toUpperCase(),
          contact: contact ? Number(contact) : null,
          sales_channel: channel ? Number(channel) : null,
          notes,
          external_id: external.trim() || null,
        };
        done(
          await save<Order>(
            "orders",
            order?.id,
            order ? payload : { ...payload, label, status: "draft" },
          ),
        );
      }}
    >
      <label>
        Order date
        <input
          type="date"
          required
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </label>
      <label>
        Currency
        <input
          required
          pattern="[A-Za-z]{3}"
          maxLength={3}
          value={cur}
          onChange={(e) => setCur(e.target.value)}
        />
      </label>
      <label>
        Contact
        <select value={contact} onChange={(e) => setContact(e.target.value)}>
          <option value="">No contact</option>
          {data.contacts.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Sales channel
        <select value={channel} onChange={(e) => setChannel(e.target.value)}>
          <option value="">No channel</option>
          {data.channels.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        External order ID
        <input
          maxLength={255}
          value={external}
          onChange={(e) => setExternal(e.target.value)}
        />
      </label>
      <label>
        Notes
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
    </Editor>
  );
}
function ItemEditor({
  item,
  order,
  data,
  done,
  close,
}: {
  item?: Item;
  order: Order;
  data: WorkspaceData;
  done: () => void;
  close: () => void;
}) {
  const [format, setFormat] = useState(String(item?.release_format ?? ""));
  const [quantity, setQuantity] = useState(String(item?.quantity ?? 1));
  const [price, setPrice] = useState(item?.unit_price ?? "");
  return (
    <Editor
      title={item ? "Edit item" : "Add item"}
      close={close}
      submit={async () => {
        await save("order-items", item?.id, {
          ...(item ? {} : { order: order.id }),
          release_format: Number(format),
          quantity: Number(quantity),
          unit_price: price,
        });
        done();
      }}
    >
      <label>
        Catalogue product
        <select
          required
          value={format}
          onChange={(e) => {
            setFormat(e.target.value);
            setPrice(
              data.formats.find((f) => String(f.id) === e.target.value)
                ?.price ?? "",
            );
          }}
        >
          <option value="">Select a format</option>
          {data.formats.map((f) => (
            <option key={f.id} value={f.id}>
              {productName(data, f.id)} ({f.stock_quantity} in stock)
            </option>
          ))}
        </select>
      </label>
      <label>
        Quantity
        <input
          type="number"
          min="1"
          max="2147483647"
          step="1"
          required
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
        />
      </label>
      <label>
        Unit price ({order.currency})
        <input
          type="number"
          min="0"
          max="99999999.99"
          step="0.01"
          required
          value={price}
          onChange={(e) => setPrice(e.target.value)}
        />
      </label>
      <p className="lm-order-note">
        Catalogue price is a suggestion only. Confirm the price in the order
        currency; no currency conversion is applied.
      </p>
    </Editor>
  );
}
function Channels({
  data,
  label,
  refresh,
}: {
  data: WorkspaceData;
  label: number;
  refresh: () => void;
}) {
  const [editing, setEditing] = useState<Channel | "new" | null>(null);
  const [name, setName] = useState("direct");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <section className="panel">
      <div className="lm-toolbar">
        <h2>Sales channels</h2>
        <Button
          disabled={busy || !!editing || data.channels.length >= 4}
          onClick={() => {
            setName(
              channelTypes.find(
                (t) => !data.channels.some((c) => c.name === t),
              ) ?? "direct",
            );
            setEditing("new");
          }}
        >
          + Add channel
        </Button>
      </div>
      <ErrorMessage error={error} />
      {editing ? (
        <Editor
          title={editing === "new" ? "New channel" : "Edit channel"}
          close={() => setEditing(null)}
          submit={async () => {
            await save(
              "sales-channels",
              editing === "new" ? undefined : editing.id,
              { label, name },
            );
            setEditing(null);
            refresh();
          }}
        >
          <label>
            Channel
            <select value={name} onChange={(e) => setName(e.target.value)}>
              {channelTypes.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
        </Editor>
      ) : null}
      {data.channels.length === 0 ? (
        <p>No sales channels yet.</p>
      ) : (
        <div className="lm-scroll">
          <table>
            <thead>
              <tr>
                <th>Channel</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.channels.map((c) => (
                <tr key={c.id}>
                  <td className="lm-status">{c.name}</td>
                  <td>
                    <div className="lm-actions">
                      <Button
                        disabled={busy || !!editing}
                        onClick={() => {
                          setName(c.name);
                          setEditing(c);
                        }}
                      >
                        Edit
                      </Button>
                      <Button
                        disabled={busy || !!editing}
                        onClick={async () => {
                          if (!window.confirm(`Delete ${c.name} channel?`))
                            return;
                          setBusy(true);
                          setError("");
                          try {
                            await remove("sales-channels", c.id);
                            refresh();
                          } catch (e) {
                            setError(errorText(e));
                          } finally {
                            setBusy(false);
                          }
                        }}
                      >
                        Delete
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
function Detail({
  order,
  data,
  refresh,
  back,
  edit,
  deleted,
}: {
  order: Order;
  data: WorkspaceData;
  refresh: () => void;
  back: () => void;
  edit: () => void;
  deleted: () => void;
}) {
  const [revision, setRevision] = useState(0);
  const result = useLoad((s) => itemsFor(order.id, s), revision);
  const [editing, setEditing] = useState<Item | "new" | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lock = useRef(false);
  const canEdit = editable(order);
  function reload() {
    setEditing(null);
    setRevision((n) => n + 1);
    refresh();
  }
  async function action(fn: () => Promise<unknown>, done: () => void) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await fn();
      done();
    } catch (e) {
      setError(errorText(e));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  const disabled = busy || !!editing;
  return (
    <>
      <section className="panel">
        <div className="lm-toolbar">
          <Button disabled={disabled} onClick={back}>
            ← All orders
          </Button>
          <span className="lm-status">{order.status}</span>
        </div>
        <h2>Order #{order.id}</h2>
        <div className="lm-order-meta">
          <div>
            <small>Date</small>
            {order.order_date}
          </div>
          <div>
            <small>Contact</small>
            {data.contacts.find((c) => c.id === order.contact)?.name ?? "—"}
          </div>
          <div>
            <small>Channel</small>
            {data.channels.find((c) => c.id === order.sales_channel)?.name ??
              "—"}
          </div>
          <div>
            <small>Total</small>
            {result.data ? money(total(result.data), order.currency) : "—"}
          </div>
          <div>
            <small>External ID</small>
            {order.external_id ?? "—"}
          </div>
        </div>
        {order.notes && <p className="lm-description">{order.notes}</p>}
        <ErrorMessage error={error} />
        <div className="lm-actions">
          {canEdit && (
            <Button disabled={disabled} onClick={edit}>
              Edit order
            </Button>
          )}
          {transitions[order.status].map((s) => (
            <Button
              key={s}
              primary={s !== "cancelled"}
              disabled={disabled || !result.data}
              onClick={() => {
                if (
                  !window.confirm(
                    s === "paid"
                      ? "Mark as paid? Django will deduct stock and record sales income."
                      : `Change status to ${s}?`,
                  )
                )
                  return;
                void action(
                  () => save("orders", order.id, { status: s }),
                  reload,
                );
              }}
            >
              {s === "paid"
                ? "Mark as paid"
                : s === "pending"
                  ? "Mark as pending"
                  : s === "shipped"
                    ? "Mark as shipped"
                    : s === "completed"
                      ? "Complete order"
                      : "Cancel order"}
            </Button>
          ))}
          {(canEdit || order.status === "cancelled") && (
            <Button
              disabled={disabled}
              onClick={() => {
                if (window.confirm(`Delete order #${order.id} and its items?`))
                  void action(() => remove("orders", order.id), deleted);
              }}
            >
              Delete order
            </Button>
          )}
        </div>
      </section>
      {editing && (
        <ItemEditor
          key={editing === "new" ? "new" : editing.id}
          item={editing === "new" ? undefined : editing}
          order={order}
          data={data}
          done={reload}
          close={() => setEditing(null)}
        />
      )}
      <section className="panel">
        <div className="lm-toolbar">
          <h2>Order items</h2>
          {canEdit && (
            <Button
              primary
              disabled={disabled || !result.data}
              onClick={() => setEditing("new")}
            >
              + Add item
            </Button>
          )}
        </div>
        <ErrorMessage error={result.error} />
        {result.error ? (
          <Button onClick={() => setRevision((n) => n + 1)}>Retry</Button>
        ) : !result.data ? (
          <p role="status">Loading items…</p>
        ) : result.data.length === 0 ? (
          <p>No items yet.</p>
        ) : (
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Qty</th>
                  <th>Unit price</th>
                  <th>Total</th>
                  {canEdit && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {result.data.map((i) => (
                  <tr key={i.id}>
                    <td>
                      {i.release_format
                        ? productName(data, i.release_format)
                        : i.product_name || "Unassigned format"}
                    </td>
                    <td>{i.quantity}</td>
                    <td>{money(cents(i.unit_price), order.currency)}</td>
                    <td>
                      {money(
                        cents(i.unit_price) * BigInt(i.quantity),
                        order.currency,
                      )}
                    </td>
                    {canEdit && (
                      <td>
                        <div className="lm-actions">
                          <Button
                            disabled={disabled}
                            onClick={() => setEditing(i)}
                          >
                            Edit
                          </Button>
                          <Button
                            disabled={disabled}
                            onClick={() => {
                              if (window.confirm("Remove this item?"))
                                void action(
                                  () => remove("order-items", i.id),
                                  reload,
                                );
                            }}
                          >
                            Delete
                          </Button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!canEdit && (
          <p className="lm-order-note">
            Items are locked for this order status.
          </p>
        )}
      </section>
    </>
  );
}
export function OrdersPage() {
  const { activeLabel } = useLabel();
  return activeLabel ? (
    <OrdersWorkspace
      key={activeLabel.id}
      label={activeLabel.id}
      currency={activeLabel.currency}
    />
  ) : null;
}
function OrdersWorkspace({
  label,
  currency,
}: {
  label: number;
  currency: string;
}) {
  const [revision, setRevision] = useState(0);
  const result = useLoad((s) => workspace(label, s), revision);
  const [selected, setSelected] = useState<number | null>(null);
  const [editing, setEditing] = useState<Order | "new" | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Status | "">("");
  const [channels, setChannels] = useState(false);
  const data = result.data;
  const order = data?.orders.find((o) => o.id === selected);
  const refresh = () => setRevision((n) => n + 1);
  const contact = (o: Order) =>
    data?.contacts.find((c) => c.id === o.contact)?.name ?? "—";
  const channel = (o: Order) =>
    data?.channels.find((c) => c.id === o.sales_channel)?.name ?? "—";
  return (
    <div className="lm-catalogue lm-orders">
      <div className="page-heading">
        <div>
          <div className="eyebrow">SALES</div>
          <h1>
            Orders<span className="heading-period">.</span>
          </h1>
          <p>Manage orders, sales channels and fulfilment.</p>
        </div>
        {data && !editing && !order && (
          <div className="lm-actions">
            <Button onClick={() => setChannels((v) => !v)}>
              {channels ? "Back to orders" : "Sales channels"}
            </Button>
            {!channels && (
              <Button primary onClick={() => setEditing("new")}>
                + New order
              </Button>
            )}
          </div>
        )}
      </div>
      <ErrorMessage error={result.error} />
      {result.error ? (
        <Button onClick={refresh}>Retry</Button>
      ) : !data ? (
        <section className="panel" role="status">
          Loading orders…
        </section>
      ) : editing ? (
        <OrderEditor
          key={editing === "new" ? "new" : editing.id}
          order={editing === "new" ? undefined : editing}
          label={label}
          currency={currency}
          data={data}
          close={() => setEditing(null)}
          done={(o) => {
            setSelected(o.id);
            setEditing(null);
            refresh();
          }}
        />
      ) : order ? (
        <Detail
          key={order.id}
          order={order}
          data={data}
          refresh={refresh}
          back={() => setSelected(null)}
          edit={() => setEditing(order)}
          deleted={() => {
            setSelected(null);
            refresh();
          }}
        />
      ) : channels ? (
        <Channels data={data} label={label} refresh={refresh} />
      ) : (
        <section className="panel">
          <div className="lm-toolbar">
            <input
              aria-label="Search orders"
              placeholder="Search ID, contact, channel…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <select
              aria-label="Filter status"
              value={filter}
              onChange={(e) => setFilter(e.target.value as Status | "")}
            >
              <option value="">All statuses</option>
              {Object.keys(transitions).map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Date</th>
                  <th>Contact</th>
                  <th>Channel</th>
                  <th>Status</th>
                  <th>Currency</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.orders
                  .filter(
                    (o) =>
                      (!filter || o.status === filter) &&
                      `${o.id} ${o.external_id ?? ""} ${contact(o)} ${channel(o)} ${o.notes}`
                        .toLowerCase()
                        .includes(query.trim().toLowerCase()),
                  )
                  .sort(
                    (a, b) =>
                      b.order_date.localeCompare(a.order_date) || b.id - a.id,
                  )
                  .map((o) => (
                    <tr key={o.id}>
                      <td>
                        #{o.id}
                        {o.external_id && <small>{o.external_id}</small>}
                      </td>
                      <td>{o.order_date}</td>
                      <td>{contact(o)}</td>
                      <td>{channel(o)}</td>
                      <td>
                        <span className="lm-status">{o.status}</span>
                      </td>
                      <td>{o.currency}</td>
                      <td>
                        <Button onClick={() => setSelected(o.id)}>View</Button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          {!data.orders.some(
            (o) =>
              (!filter || o.status === filter) &&
              `${o.id} ${o.external_id ?? ""} ${contact(o)} ${channel(o)} ${o.notes}`
                .toLowerCase()
                .includes(query.trim().toLowerCase()),
          ) && <p>No matching orders.</p>}
        </section>
      )}
    </div>
  );
}
