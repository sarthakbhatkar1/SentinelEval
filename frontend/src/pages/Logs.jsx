import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api from "../api/client";
import { Badge, Spinner, EmptyState } from "../components/ui";

export default function Logs() {
  const [logs, setLogs] = useState([]);
  const [meta, setMeta] = useState({});
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();

  const model = searchParams.get("model") || "";
  const provider = searchParams.get("provider") || "";
  const status = searchParams.get("status") || "";
  const runId = searchParams.get("run_id") || "";
  const page = parseInt(searchParams.get("page") || "1", 10);
  const limit = 50;

  useEffect(() => {
    setLoading(true);
    const params = { limit, offset: (page - 1) * limit };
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
  }, [model, provider, status, runId, page]);

  const setParam = (key, value) => {
    value ? searchParams.set(key, value) : searchParams.delete(key);
    searchParams.delete("page");
    setSearchParams(searchParams);
  };

  if (loading) return <Spinner />;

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
    transition: "border-color 0.15s",
  });

  return (
    <div className="space-y-6">
      <div className="page-header">
        <h2>LLM Call Logs</h2>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap items-center">
        <select
          value={provider}
          onChange={(e) => setParam("provider", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All providers</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="azure">Azure</option>
          <option value="ollama">Ollama</option>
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
            <span>run: {runId.slice(0, 8)}…</span>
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
                    <th className="px-6">Model</th>
                    <th>Provider</th>
                    <th>Status</th>
                    <th>Latency</th>
                    <th>Tokens (in/out)</th>
                    <th>Cost</th>
                    <th>Score</th>
                    <th className="pr-6">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log) => (
                    <tr key={log.log_id}>
                      <td className="px-6">
                        <span className="td-mono">{log.model}</span>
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
                        <span
                          style={{
                            fontFamily: "JetBrains Mono, monospace",
                            fontSize: "12px",
                            color: "var(--text-secondary)",
                          }}
                        >
                          {log.latency_ms.toFixed(0)}ms
                        </span>
                      </td>
                      <td>
                        <span
                          style={{
                            fontFamily: "JetBrains Mono, monospace",
                            fontSize: "12px",
                            color: "var(--text-muted)",
                          }}
                        >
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
                        {log.eval_score !== null &&
                        log.eval_score !== undefined ? (
                          <span
                            style={{
                              fontFamily: "JetBrains Mono, monospace",
                              fontSize: "12px",
                              color: "var(--text-secondary)",
                            }}
                          >
                            {(log.eval_score * 100).toFixed(1)}%
                          </span>
                        ) : (
                          <span style={{ color: "var(--text-muted)" }}>—</span>
                        )}
                      </td>
                      <td className="pr-6">
                        <span
                          style={{
                            fontFamily: "JetBrains Mono, monospace",
                            fontSize: "11px",
                            color: "var(--text-muted)",
                          }}
                        >
                          {new Date(log.created_at).toLocaleString()}
                        </span>
                      </td>
                    </tr>
                  ))}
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
                {logs.length} of {meta.total || "?"} logs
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
