import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../api/client";
import {
  StatusBadge,
  ScoreBadge,
  Badge,
  Spinner,
  EmptyState,
  Button,
} from "../components/ui";

const PAGE_SIZE = 25;

export default function Runs() {
  const [runs, setRuns] = useState([]);
  const [meta, setMeta] = useState({});
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();

  const provider = searchParams.get("provider") || "";
  const status = searchParams.get("status") || "";
  const page = parseInt(searchParams.get("page") || "1", 10);

  useEffect(() => {
    setLoading(true);
    const params = {
      limit: PAGE_SIZE,
      offset: (page - 1) * PAGE_SIZE,
    };
    if (provider) params.provider = provider;
    if (status) params.status = status;
    api
      .get("/runs", { params })
      .then((res) => {
        setRuns(res.data || []);
        setMeta(res.meta || {});
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [provider, status, page]);

  const setParam = (key, value) => {
    if (value) searchParams.set(key, value);
    else searchParams.delete(key);
    searchParams.delete("page");
    setSearchParams(searchParams);
  };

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

  if (loading) return <Spinner />;

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="page-header flex items-center justify-between">
        <h2>Eval Runs</h2>
        <Link to="/runs/new">
          <Button>+ New Run</Button>
        </Link>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <select
          value={provider}
          onChange={(e) => setParam("provider", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All providers</option>
          <option value="mock">Mock</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="azure">Azure</option>
          <option value="ollama">Ollama</option>
          <option value="databricks">Databricks</option>
          <option value="custom">Custom</option>
        </select>
        <select
          value={status}
          onChange={(e) => setParam("status", e.target.value)}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="running">Running</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {/* Table */}
      <div
        style={{
          background: "var(--bg-surface)",
          border: "1px solid var(--border)",
          borderRadius: "2px",
        }}
      >
        {runs.length === 0 ? (
          <EmptyState
            message="No eval runs found"
            hint="Adjust your filter or start a new run"
          />
        ) : (
          <>
          <table className="sentinel-table">
            <thead>
              <tr>
                <th className="px-6">#</th>
                <th>Suite</th>
                <th>Model</th>
                <th>Provider</th>
                <th>Rubric</th>
                <th>Status</th>
                <th>Score</th>
                <th>Gate</th>
                <th>Pass / Fail</th>
                <th>Regression</th>
                <th className="pr-6">Created</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.run_id}>
                  <td className="px-6">
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--text-muted)",
                      }}
                    >
                      #{r.sequence_num ?? "—"}
                    </span>
                  </td>
                  <td>
                    <Link
                      to={`/runs/${r.run_id}`}
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--accent-blue)",
                        textDecoration: "none",
                      }}
                    >
                      {r.suite_name}
                    </Link>
                  </td>
                  <td>
                    <span className="td-mono">{r.model}</span>
                  </td>
                  <td>
                    <span
                      style={{
                        fontFamily: "DM Sans, sans-serif",
                        fontSize: "12px",
                        color: "var(--text-secondary)",
                      }}
                    >
                      {r.provider}
                    </span>
                  </td>
                  <td>
                    <Badge>{r.scoring_rubric}</Badge>
                  </td>
                  <td>
                    <StatusBadge status={r.status} />
                  </td>
                  <td>
                    <ScoreBadge score={r.score} />
                  </td>
                  <td>
                    {r.gate_passed === true ? (
                      <Badge variant="success">PASS</Badge>
                    ) : r.gate_passed === false ? (
                      <Badge variant="danger">FAIL</Badge>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>—</span>
                    )}
                  </td>
                  <td>
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--accent-green)",
                      }}
                    >
                      {r.passed_count}
                    </span>
                    <span style={{ color: "var(--text-muted)" }}>{" / "}</span>
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--accent-red)",
                      }}
                    >
                      {r.failed_count}
                    </span>
                  </td>
                  <td>
                    {r.regression_flagged ? (
                      <Badge variant="danger">REGRESSION</Badge>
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
                      {new Date(r.created_at).toLocaleString()}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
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
              {runs.length} of {meta.total ?? "?"} runs
              {meta.total ? ` · page ${page}` : ""}
            </p>
            <div className="flex gap-2 items-center">
              <button
                disabled={page <= 1}
                onClick={() => setParam("page", String(page - 1))}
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
                disabled={!meta.has_more}
                onClick={() => setParam("page", String(page + 1))}
                style={paginationBtn(!meta.has_more)}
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
