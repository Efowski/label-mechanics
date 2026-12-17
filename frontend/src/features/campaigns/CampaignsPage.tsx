import { useState } from "react";
import { useLabel } from "../../hooks/useLabel";
import { formatMoney } from "../dashboard/data";
import {
  Actions,
  Editor,
  Status,
  choices,
  deleteRecord,
  saveRecord,
  strings,
  useRecords,
} from "./shared";
import type { Field } from "./shared";
import "../releases/releases.css";
import "./campaigns.css";
const types = {
  social: "Social media",
  paid_ads: "Paid advertising",
  outreach: "Promo outreach",
  other: "Other",
};
const metricTypes = {
  views: "Views",
  clicks: "Clicks",
  reach: "Reach",
  promos_sent: "Promos sent",
  responses: "Responses",
};
const coverageTypes = {
  online_review: "Online review",
  print_review: "Print review",
  interview: "Interview",
  feature: "Feature",
  other: "Other",
};
type Metric = {
  id: number;
  metric_type: keyof typeof metricTypes;
  value: string;
};
type Coverage = {
  id: number;
  coverage_type: keyof typeof coverageTypes;
  publication: string;
  title: string;
  url: string;
  published_at: string | null;
};
type Amount = string | number | null;
type Campaign = {
  id: number;
  release: number;
  name: string;
  campaign_type: keyof typeof types;
  channel: string;
  start_date: string;
  end_date: string | null;
  goal: string;
  notes: string;
  utm_campaign: string;
  metrics: Metric[];
  coverage: Coverage[];
  total_cost: Record<string, number | string>;
  results_summary: Record<string, Amount | Record<string, Amount>>;
};
type Release = { id: number; title: string; artist: string };
const campaignPath = "/campaigns/",
  metricPath = "/campaign-metrics/",
  coveragePath = "/coverage/";
const blank = {
  name: "",
  release: "",
  campaign_type: "other",
  channel: "",
  start_date: "",
  end_date: "",
  goal: "",
  notes: "",
  utm_campaign: "",
};
export function CampaignsPage() {
  const { activeLabel } = useLabel();
  return activeLabel ? (
    <Campaigns
      key={activeLabel.id}
      label={activeLabel.id}
      name={activeLabel.name}
    />
  ) : null;
}
function Campaigns({ label, name }: { label: number; name: string }) {
  const [rev, setRev] = useState(0);
  const refresh = () => setRev((v) => v + 1);
  const [search, setSearch] = useState("");
  const [type, setType] = useState("");
  const [release, setRelease] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const [editing, setEditing] = useState<Campaign | "new" | null>(null);
  const campaigns = useRecords<Campaign[]>(
    `${campaignPath}?label=${label}`,
    rev,
  );
  const releases = useRecords<Release[]>(`/releases/?label=${label}`, rev);
  const items = campaigns.data ?? [];
  const releaseItems = releases.data ?? [];
  const current = items.find((c) => c.id === selected);
  const releaseName = (id: number) => {
    const r = releaseItems.find((r) => r.id === id);
    return r ? `${r.artist} — ${r.title}` : `Release #${id}`;
  };
  const fields: Field[] = [
    { key: "name", label: "Campaign name", required: true, max: 250 },
    {
      key: "release",
      label: "Release",
      required: true,
      disabled: editing !== "new",
      options: releaseItems.map((r) => ({
        value: String(r.id),
        label: releaseName(r.id),
      })),
    },
    {
      key: "campaign_type",
      label: "Type",
      required: true,
      options: choices(types),
    },
    { key: "channel", label: "Channel", max: 100 },
    { key: "start_date", label: "Start date", type: "date", required: true },
    { key: "end_date", label: "End date", type: "date" },
    { key: "utm_campaign", label: "UTM campaign", max: 255 },
    { key: "goal", label: "Goal", type: "textarea" },
    { key: "notes", label: "Notes", type: "textarea" },
  ];
  return (
    <div className="lm-catalogue lm-campaigns">
      <div className="page-heading">
        <h1>Campaigns</h1>
        <p>Promotion, media coverage and measurable results · {name}</p>
      </div>
      <Status
        error={campaigns.error || releases.error}
        loading={campaigns.loading || releases.loading}
      />
      <section className="panel">
        <div className="lm-toolbar">
          <h2>Campaigns</h2>
          <div className="lm-actions">
            <button className="outline-button" onClick={refresh}>
              Refresh
            </button>
            <button
              className="primary-button"
              disabled={!releaseItems.length || !!editing}
              onClick={() => setEditing("new")}
            >
              New campaign
            </button>
          </div>
        </div>
        <div className="lm-toolbar">
          <input
            aria-label="Search campaigns"
            placeholder="Search campaigns"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select
            aria-label="Campaign type"
            value={type}
            onChange={(e) => setType(e.target.value)}
          >
            <option value="">All types</option>
            {choices(types).map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by release"
            value={release}
            onChange={(e) => setRelease(e.target.value)}
          >
            <option value="">All releases</option>
            {releaseItems.map((r) => (
              <option key={r.id} value={r.id}>
                {releaseName(r.id)}
              </option>
            ))}
          </select>
        </div>
        {!releases.loading && !releaseItems.length && (
          <p>Create a release before adding a campaign.</p>
        )}
        <div className="lm-scroll">
          <table>
            <thead>
              <tr>
                <th>Campaign</th>
                <th>Type</th>
                <th>Dates</th>
                <th>Recorded costs</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items
                .filter(
                  (c) =>
                    (!type || c.campaign_type === type) &&
                    (!release || String(c.release) === release) &&
                    `${c.name} ${c.channel} ${releaseName(c.release)}`
                      .toLowerCase()
                      .includes(search.toLowerCase()),
                )
                .map((c) => (
                  <tr key={c.id}>
                    <td>
                      {c.name}
                      <small>{releaseName(c.release)}</small>
                    </td>
                    <td>{types[c.campaign_type]}</td>
                    <td>
                      {c.start_date} – {c.end_date ?? "Open"}
                    </td>
                    <td>
                      {Object.entries(c.total_cost).map(([cur, v]) => (
                        <div key={cur}>{formatMoney(v, cur)}</div>
                      ))}
                      {!Object.keys(c.total_cost).length && "Not recorded"}
                    </td>
                    <td>
                      <button
                        className="outline-button"
                        onClick={() => {
                          setSelected(c.id);
                          setEditing(null);
                        }}
                      >
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
        {!campaigns.loading && !items.length && <p>No campaigns yet.</p>}
      </section>
      {editing && (
        <Editor
          key={editing === "new" ? "editor-new" : `editor-${editing.id}`}
          title={editing === "new" ? "New campaign" : "Edit campaign"}
          fields={fields}
          initial={editing === "new" ? blank : strings(editing)}
          close={() => setEditing(null)}
          save={async (v) => {
            const body = {
              name: v.name,
              release: Number(v.release),
              campaign_type: v.campaign_type,
              channel: v.channel,
              start_date: v.start_date,
              end_date: v.end_date || null,
              goal: v.goal,
              notes: v.notes,
              utm_campaign: v.utm_campaign,
            };
            await saveRecord(
              campaignPath,
              editing === "new" ? undefined : editing.id,
              body,
            );
            setEditing(null);
            refresh();
          }}
        />
      )}
      {current && (
        <Details
          key={current.id}
          campaign={current}
          releaseName={releaseName(current.release)}
          refresh={refresh}
          edit={() => setEditing(current)}
          remove={async () => {
            await deleteRecord(campaignPath, current.id);
            setSelected(null);
            setEditing(null);
            refresh();
          }}
          close={() => setSelected(null)}
        />
      )}
    </div>
  );
}
function Details({
  campaign: c,
  releaseName,
  refresh,
  edit,
  remove,
  close,
}: {
  campaign: Campaign;
  releaseName: string;
  refresh: () => void;
  edit: () => void;
  remove: () => Promise<void>;
  close: () => void;
}) {
  const [tab, setTab] = useState("Results");
  const [metric, setMetric] = useState<Metric | "new" | null>(null);
  const [coverage, setCoverage] = useState<Coverage | "new" | null>(null);
  const available = choices(metricTypes).filter(
    (o) =>
      !c.metrics.some(
        (m) =>
          m.metric_type === o.value &&
          (metric === "new" || m.id !== metric?.id),
      ),
  );
  const metricFields: Field[] = [
    { key: "metric_type", label: "Metric", required: true, options: available },
    { key: "value", label: "Cumulative value", type: "number", required: true },
  ];
  const coverageFields: Field[] = [
    {
      key: "coverage_type",
      label: "Type",
      required: true,
      options: choices(coverageTypes),
    },
    { key: "publication", label: "Publication", required: true, max: 200 },
    { key: "title", label: "Title", max: 250 },
    {
      key: "url",
      label: "URL (required for online reviews)",
      type: "url",
      max: 200,
    },
    { key: "published_at", label: "Published date", type: "date" },
  ];
  return (
    <section className="panel">
      <div className="lm-toolbar">
        <div>
          <h2>{c.name}</h2>
          <p>
            {releaseName} · {types[c.campaign_type]} ·{" "}
            {c.channel || "No channel"}
          </p>
        </div>
        <Actions edit={edit} remove={remove}>
          <button className="outline-button" onClick={close}>
            Close details
          </button>
        </Actions>
      </div>
      <p className="lm-description">{c.goal}</p>
      <p className="lm-description">{c.notes}</p>
      <div className="lm-tabs">
        {["Results", "Metrics", "Media coverage"].map((t) => (
          <button
            key={t}
            className={tab === t ? "primary-button" : "outline-button"}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "Results" && <Results campaign={c} />}
      {tab === "Metrics" && (
        <>
          <div className="lm-toolbar">
            <p>One cumulative value per metric type.</p>
            <button
              className="primary-button"
              disabled={!!metric || c.metrics.length >= 5}
              onClick={() => setMetric("new")}
            >
              Add metric
            </button>
          </div>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Metric</th>
                  <th>Value</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {c.metrics.map((m) => (
                  <tr key={m.id}>
                    <td>{metricTypes[m.metric_type]}</td>
                    <td>{m.value}</td>
                    <td>
                      <Actions
                        edit={() => setMetric(m)}
                        remove={async () => {
                          await deleteRecord(metricPath, m.id);
                          setMetric(null);
                          refresh();
                        }}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!c.metrics.length && <p>No metrics recorded.</p>}
          {metric && (
            <Editor
              key={metric === "new" ? "new" : metric.id}
              title={metric === "new" ? "Add metric" : "Edit metric"}
              fields={metricFields}
              initial={
                metric === "new"
                  ? { metric_type: "", value: "" }
                  : strings(metric)
              }
              close={() => setMetric(null)}
              save={async (v) => {
                await saveRecord(
                  metricPath,
                  metric === "new" ? undefined : metric.id,
                  {
                    campaign: c.id,
                    metric_type: v.metric_type,
                    value: v.value,
                  },
                );
                setMetric(null);
                refresh();
              }}
            />
          )}
        </>
      )}
      {tab === "Media coverage" && (
        <>
          <div className="lm-toolbar">
            <h3>Publications</h3>
            <button
              className="primary-button"
              disabled={!!coverage}
              onClick={() => setCoverage("new")}
            >
              Add coverage
            </button>
          </div>
          <div className="lm-scroll">
            <table>
              <thead>
                <tr>
                  <th>Publication</th>
                  <th>Type</th>
                  <th>Date</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {c.coverage.map((m) => (
                  <tr key={m.id}>
                    <td>
                      {m.publication}
                      <small>{m.title}</small>
                      {/^https?:\/\//i.test(m.url) && (
                        <a href={m.url} target="_blank" rel="noreferrer">
                          Open publication
                        </a>
                      )}
                    </td>
                    <td>{coverageTypes[m.coverage_type]}</td>
                    <td>{m.published_at ?? "—"}</td>
                    <td>
                      <Actions
                        edit={() => setCoverage(m)}
                        remove={async () => {
                          await deleteRecord(coveragePath, m.id);
                          setCoverage(null);
                          refresh();
                        }}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!c.coverage.length && <p>No coverage recorded.</p>}
          {coverage && (
            <Editor
              key={coverage === "new" ? "new" : coverage.id}
              title={coverage === "new" ? "Add coverage" : "Edit coverage"}
              fields={coverageFields}
              initial={
                coverage === "new"
                  ? {
                      coverage_type: "",
                      publication: "",
                      title: "",
                      url: "",
                      published_at: "",
                    }
                  : strings(coverage)
              }
              close={() => setCoverage(null)}
              save={async (v) => {
                await saveRecord(
                  coveragePath,
                  coverage === "new" ? undefined : coverage.id,
                  {
                    campaign: c.id,
                    coverage_type: v.coverage_type,
                    publication: v.publication,
                    title: v.title,
                    url: v.url,
                    published_at: v.published_at || null,
                  },
                );
                setCoverage(null);
                refresh();
              }}
            />
          )}
        </>
      )}
    </section>
  );
}
function Results({ campaign: c }: { campaign: Campaign }) {
  const labels: Record<string, string> = {
    coverage_count: "Publications",
    views: "Views",
    reach: "Reach",
    link_clicks: "Link clicks",
    clicks_per_100_views: "Clicks per 100 views",
    cpc: "Cost per click",
    cpm: "Cost per 1,000 views",
    promos_sent: "Promos sent",
    responses: "Responses",
    response_rate: "Responses per 100 promos",
    coverage_rate: "Publications per 100 promos",
    cost_per_coverage: "Cost per publication",
    cost_per_response: "Cost per response",
  };
  return (
    <>
      <h3>Recorded campaign costs</h3>
      <div className="lm-result-grid">
        {Object.entries(c.total_cost).map(([cur, v]) => (
          <div key={cur}>
            <small>{cur}</small>
            <strong>{formatMoney(v, cur)}</strong>
          </div>
        ))}
      </div>
      {!Object.keys(c.total_cost).length && (
        <p>
          No recorded expenses. Assign expenses to this campaign in Economics.
        </p>
      )}
      <h3>Results summary</h3>
      <div className="lm-result-grid">
        {Object.entries(c.results_summary).map(([k, v]) => (
          <div key={k}>
            <small>{labels[k] ?? k}</small>
            {v !== null && typeof v === "object" ? (
              Object.keys(v).length ? (
                Object.entries(v).map(([cur, n]) => (
                  <strong key={cur}>
                    {n === null ? `${cur} —` : formatMoney(n, cur)}
                  </strong>
                ))
              ) : (
                <strong>—</strong>
              )
            ) : (
              <strong>
                {v === null
                  ? "—"
                  : Number(v).toLocaleString("en-IE", {
                      maximumFractionDigits: 2,
                    })}
                {v !== null &&
                [
                  "clicks_per_100_views",
                  "response_rate",
                  "coverage_rate",
                ].includes(k)
                  ? "%"
                  : ""}
              </strong>
            )}
          </div>
        ))}
      </div>
      <p className="lm-description">
        Costs include all recorded campaign expenses. Views are not necessarily
        ad impressions. Publications per 100 promos is not a unique-recipient
        conversion rate. No sales attribution or ROI is inferred.
      </p>
    </>
  );
}
