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

export default function Runs() {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();

  const provider = searchParams.get("provider") || "";

  useEffect(() => {
    const params = {};
    if (provider) params.provider = provider;
    api
      .get("/runs", { params })
      .then((res) => setRuns(res.data || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [provider]);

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
      <div className="flex gap-3">
        <select
          value={provider}
          onChange={(e) => {
            const val = e.target.value;
            val
              ? searchParams.set("provider", val)
              : searchParams.delete("provider");
            setSearchParams(searchParams);
          }}
          className="sentinel-input"
          style={{ width: "auto" }}
        >
          <option value="">All providers</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="azure">Azure</option>
          <option value="ollama">Ollama</option>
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
          <table className="sentinel-table">
            <thead>
              <tr>
                <th className="px-6">Suite</th>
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
        )}
      </div>
    </div>
  );
}
