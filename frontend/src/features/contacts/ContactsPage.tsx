import { useState } from "react";
import { useLabel } from "../../hooks/useLabel";
import {
  Actions,
  Editor,
  Status,
  deleteRecord,
  saveRecord,
  strings,
  useRecords,
} from "../campaigns/shared";
import type { Field } from "../campaigns/shared";
import "../releases/releases.css";
type Contact = {
  id: number;
  label: number;
  name: string;
  email: string;
  website: string;
  notes: string;
  contact_type: string;
};
const path = "/contacts/";
const fields: Field[] = [
  { key: "name", label: "Name", required: true, max: 100 },
  { key: "email", label: "Email", type: "email", max: 254 },
  { key: "website", label: "Website", type: "url", max: 200 },
  { key: "contact_type", label: "Contact type", max: 50 },
  { key: "notes", label: "Notes", type: "textarea" },
];
export function ContactsPage() {
  const { activeLabel } = useLabel();
  return activeLabel ? (
    <Contacts
      key={activeLabel.id}
      label={activeLabel.id}
      name={activeLabel.name}
    />
  ) : null;
}
function Contacts({ label, name }: { label: number; name: string }) {
  const [rev, setRev] = useState(0);
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState<Contact | "new" | null>(null);
  const records = useRecords<Contact[]>(`${path}?label=${label}`, rev);
  const refresh = () => setRev((v) => v + 1);
  const items = (records.data ?? []).filter((c) =>
    `${c.name} ${c.email} ${c.contact_type} ${c.notes}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  return (
    <div className="lm-catalogue">
      <div className="page-heading">
        <h1>Contacts</h1>
        <p>People and organisations · {name}</p>
      </div>
      <Status error={records.error} loading={records.loading} />
      <section className="panel">
        <div className="lm-toolbar">
          <input
            aria-label="Search contacts"
            placeholder="Search contacts"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <div className="lm-actions">
            <button className="outline-button" onClick={refresh}>
              Refresh
            </button>
            <button
              className="primary-button"
              disabled={!!editing}
              onClick={() => setEditing("new")}
            >
              New contact
            </button>
          </div>
        </div>
        <div className="lm-scroll">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Type</th>
                <th>Email / website</th>
                <th>Notes</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td>{c.name}</td>
                  <td>{c.contact_type || "—"}</td>
                  <td>
                    {c.email || "—"}
                    <small>
                      {/^https?:\/\//i.test(c.website) ? (
                        <a href={c.website} target="_blank" rel="noreferrer">
                          Website
                        </a>
                      ) : (
                        c.website
                      )}
                    </small>
                  </td>
                  <td className="lm-description">{c.notes || "—"}</td>
                  <td>
                    <Actions
                      edit={() => setEditing(c)}
                      remove={async () => {
                        await deleteRecord(path, c.id);
                        setEditing(null);
                        refresh();
                      }}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!records.loading && !items.length && <p>No matching contacts.</p>}
      </section>
      {editing && (
        <Editor
          key={editing === "new" ? "new" : editing.id}
          title={editing === "new" ? "New contact" : "Edit contact"}
          fields={fields}
          initial={
            editing === "new"
              ? {
                  name: "",
                  email: "",
                  website: "",
                  contact_type: "",
                  notes: "",
                }
              : strings(editing)
          }
          close={() => setEditing(null)}
          save={async (v) => {
            await saveRecord(path, editing === "new" ? undefined : editing.id, {
              label,
              name: v.name,
              email: v.email,
              website: v.website,
              contact_type: v.contact_type,
              notes: v.notes,
            });
            setEditing(null);
            refresh();
          }}
        />
      )}
    </div>
  );
}
