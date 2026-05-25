import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../api/client";
import { Badge, Spinner, EmptyState } from "../components/ui";

const SORTS = [
  ["by_run", "By run"],
  ["recent", "Most recent"],
  ["provider", "By provider"],
  ["status", "By status"],
  ["latency", "Latency (high → low)"],
  ["cost", "Cost (high → low)"],
];

export default function Logs() {
  const [logs, setLogs] = useState([]);
  const [meta, setMeta] = useState({});
  const [loading, setLoading] = useState(true);
  const [providers, setProviders] = useState([]);
  const [searchParams, setSearchParams] = useSearchParams();

  const model = searchParams.get("model") || "";
  const provider = searchParams.get("provider") || "";
  const status = searchParams.get("status") || "";
  const runId = searchParams.get("run_id") || "";
  const sort = searchParams.get("sort") || "by_run";
  const page = parseInt(searchParams.get("page") || "1", 10);
  const limit = 50;

  useEffect(() => {
    api
      .get("/providers")
      .then((res) => setProviders(res.data || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = { limit, offset: (page - 1) * limit, sort };
    if (model) params.model = model;
    if (provider) params.provider = provider;
    if (status) params.status = status;
    if (runId) params.run_id = runId;

    api
      .get("/logs", { params })
      .then((res) => {
        setLogs(res.data || []);
        setMeta(res.meta || {});
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [model, provider, status, runId, sort, page]);

  const setParam = (key, value) => {
    if (value) searchParams.set(key, value);
    else searchParams.delete(key);
    searchParams.delete("page");
    setSearchParams(searchParams);
  };

  if (loading && logs.length === 0) return <Spinner />;

  const paginationBtn = (disabled) => ({
    fontFamily: "JetBrains Mono, monospace",
    fontSize: "11px",
    padding: "5px 12px",
    borderRadius: "2px",
    border: "1px solid var(--border)",
    background: "transparent",
    color: disabled ? "var(--text-muted)" : "var(--text-secondary)",
    cursor: disabled ? "not-allowed" : "pointer",
    opacity: disabled ? 0.4 : 1,
  });

  // Group rows visually when sorting by_run so the user sees "Run #N"
  // headers in the table. Otherwise render flat.
  const grouped = sort === "by_run" && !runId;
  const groupedRows = [];
  if (grouped) {
    let lastRun = "__none__";
    for (const log of logs) {
      const key = log.run_id || "standalone";
      if (key !== lastRun) {
        groupedRows.push({ type: "header", log });
        lastRun = key;
      }
      groupedRows.push({ type: "row", log });
    }
  }

  return (
    <div className="space-y-6">
      <div className="page-header">
        <h2>LLM Call Logs</h2>
      </div>

      {/* Filters + sort */}
      <div className="flex gap-3 flex-wrap items-center">
        <select
          value={sort}
          onChange={(e) => setParam("sort", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          {SORTS.map(([key, label]) => (
            <option key={key} value={key}>
              Sort: {label}
            </option>
          ))}
        </select>
        <select
          value={provider}
          onChange={(e) => setParam("provider", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All providers</option>
          {(providers.length
            ? providers
            : [
                { name: "mock" },
                { name: "openai" },
                { name: "anthropic" },
                { name: "azure" },
                { name: "ollama" },
                { name: "databricks" },
                { name: "custom" },
              ]
          ).map((p) => (
            <option key={p.name} value={p.name}>
              {p.name}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setParam("status", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All statuses</option>
          <option value="success">Success</option>
          <option value="guardrail_blocked">Guardrail Blocked</option>
          <option value="provider_error">Provider Error</option>
          <option value="timeout">Timeout</option>
        </select>
        <input
          type="text"
          value={model}
          onChange={(e) => setParam("model", e.target.value)}
          placeholder="Filter by model..."
          className="sentinel-input"
          style={{ width: "200px" }}
        />
        {runId && (
          <div
            className="flex items-center gap-2"
            style={{
              fontFamily: "JetBrains Mono, monospace",
              fontSize: "11px",
              color: "var(--accent-blue)",
              background: "rgba(59,130,246,0.08)",
              border: "1px solid rgba(59,130,246,0.25)",
              borderRadius: "2px",
              padding: "4px 8px",
            }}
          >
            <span>run filter: {runId.slice(0, 8)}…</span>
            <button
              onClick={() => setParam("run_id", "")}
              style={{
                background: "none",
                border: "none",
                color: "var(--text-muted)",
                cursor: "pointer",
                padding: "0",
                lineHeight: 1,
                fontSize: "13px",
              }}
              title="Clear run filter"
            >
              ×
            </button>
          </div>
        )}
      </div>

      {/* Table */}
      <div
        style={{
          background: "var(--bg-surface)",
          border: "1px solid var(--border)",
          borderRadius: "2px",
        }}
      >
        {logs.length === 0 ? (
          <EmptyState
            message="No logs found"
            hint="Adjust filters or run an evaluation to generate logs"
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="sentinel-table">
                <thead>
                  <tr>
                    <th className="px-6">Run</th>
                    <th>Suite / Dataset</th>
                    <th>Provider</th>
                    <th>Model</th>
                    <th>Status</th>
                    <th>Latency</th>
                    <th>Tokens (in/out)</th>
                    <th>Cost</th>
                    <th>Score</th>
                    <th className="pr-6">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {grouped
                    ? groupedRows.map((entry, i) => {
                        if (entry.type === "header") {
                          const l = entry.log;
                          return (
                            <tr key={`hdr-${i}`}>
                              <td
                                colSpan={10}
                                style={{
                                  background: "var(--bg-elevated)",
                                  padding: "8px 24px",
                                  borderTop: "1px solid var(--border)",
                                  borderBottom: "1px solid var(--border-subtle)",
                                  fontFamily: "JetBrains Mono, monospace",
                                  fontSize: "11px",
                                  color: "var(--text-secondary)",
                                }}
                              >
                                {l.run_id ? (
                                  <Link
                                    to={`/runs/${l.run_id}`}
                                    style={{
                                      color: "var(--accent-blue)",
                                      textDecoration: "none",
                                    }}
                                  >
                                    Run #{l.run_sequence_num ?? "—"}{" "}
                                    <span style={{ color: "var(--text-primary)" }}>
                                      {l.suite_name || "(unnamed suite)"}
                                    </span>
                                  </Link>
                                ) : (
                                  <span style={{ color: "var(--text-muted)" }}>
                                    Standalone calls (no run)
                                  </span>
                                )}
                                {l.dataset_id && (
                                  <span
                                    style={{
                                      color: "var(--text-muted)",
                                      marginLeft: "12px",
                                    }}
                                  >
                                    · dataset {String(l.dataset_id).slice(0, 8)}
                                  </span>
                                )}
                              </td>
                            </tr>
                          );
                        }
                        return <LogRow key={entry.log.log_id} log={entry.log} compact />;
                      })
                    : logs.map((log) => <LogRow key={log.log_id} log={log} />)}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div
              className="flex items-center justify-between px-6 py-3"
              style={{ borderTop: "1px solid var(--border-subtle)" }}
            >
              <p
                style={{
                  fontFamily: "JetBrains Mono, monospace",
                  fontSize: "11px",
                  color: "var(--text-muted)",
                }}
              >
                {logs.length} of {meta.total ?? "?"} logs · sort: {meta.sort || sort}
              </p>
              <div className="flex gap-2 items-center">
                <button
                  disabled={page <= 1}
                  onClick={() => {
                    searchParams.set("page", String(page - 1));
                    setSearchParams(searchParams);
                  }}
                  style={paginationBtn(page <= 1)}
                >
                  ← Prev
                </button>
                <span
                  style={{
                    fontFamily: "JetBrains Mono, monospace",
                    fontSize: "11px",
                    color: "var(--text-muted)",
                    padding: "0 8px",
                  }}
                >
                  {page}
                </span>
                <button
                  disabled={logs.length < limit}
                  onClick={() => {
                    searchParams.set("page", String(page + 1));
                    setSearchParams(searchParams);
                  }}
                  style={paginationBtn(logs.length < limit)}
                >
                  Next →
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// LogRow — extracted so flat and grouped tables share the same cell layout.
// `compact` removes the "Run" + "Suite" columns since the group header
// already shows that context.
// ---------------------------------------------------------------------------
function LogRow({ log, compact = false }) {
  const monoMuted = {
    fontFamily: "JetBrains Mono, monospace",
    fontSize: "12px",
    color: "var(--text-muted)",
  };
  const monoSecondary = {
    fontFamily: "JetBrains Mono, monospace",
    fontSize: "12px",
    color: "var(--text-secondary)",
  };

  return (
    <tr>
      {/* Run cell */}
      <td className="px-6">
        {compact ? (
          <span style={{ color: "var(--text-muted)", fontSize: "11px" }}>↳</span>
        ) : log.run_id ? (
          <Link
            to={`/runs/${log.run_id}`}
            style={{
              fontFamily: "JetBrains Mono, monospace",
              fontSize: "12px",
              color: "var(--accent-blue)",
              textDecoration: "none",
            }}
          >
            #{log.run_sequence_num ?? "—"}
          </Link>
        ) : (
          <span style={monoMuted}>—</span>
        )}
      </td>
      {/* Suite cell */}
      <td>
        {compact ? null : log.suite_name ? (
          <span
            style={{
              fontFamily: "DM Sans, sans-serif",
              fontSize: "12px",
              color: "var(--text-secondary)",
            }}
          >
            {log.suite_name}
          </span>
        ) : (
          <span style={monoMuted}>(standalone)</span>
        )}
      </td>
      <td>
        <span
          style={{
            fontFamily: "DM Sans, sans-serif",
            fontSize: "12px",
            color: "var(--text-secondary)",
          }}
        >
          {log.provider}
        </span>
      </td>
      <td>
        <span className="td-mono">{log.model}</span>
      </td>
      <td>
        <Badge
          variant={
            log.status === "success"
              ? "success"
              : log.status === "guardrail_blocked"
                ? "warning"
                : "danger"
          }
        >
          {log.status}
        </Badge>
      </td>
      <td>
        <span style={monoSecondary}>{log.latency_ms.toFixed(0)}ms</span>
      </td>
      <td>
        <span style={monoMuted}>
          {log.input_tokens} / {log.output_tokens}
        </span>
      </td>
      <td>
        <span
          style={{
            fontFamily: "JetBrains Mono, monospace",
            fontSize: "12px",
            color: "var(--accent-green)",
          }}
        >
          ${log.cost_usd.toFixed(5)}
        </span>
      </td>
      <td>
        {log.eval_score != null ? (
          <span style={monoSecondary}>{(log.eval_score * 100).toFixed(1)}%</span>
        ) : (
          <span style={{ color: "var(--text-muted)" }}>—</span>
        )}
      </td>
      <td className="pr-6">
        <span style={{ ...monoMuted, fontSize: "11px" }}>
          {new Date(log.created_at).toLocaleString()}
        </span>
      </td>
    </tr>
  );
}
