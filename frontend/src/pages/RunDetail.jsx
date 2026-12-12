import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../api/client";
import {
  Card,
  Badge,
  StatusBadge,
  ScoreBadge,
  SeverityBadge,
  Spinner,
  EmptyState,
} from "../components/ui";

const mono = { fontFamily: "JetBrains Mono, monospace" };
const sans = { fontFamily: "DM Sans, sans-serif" };

export default function RunDetail() {
  const { runId } = useParams();
  const [run, setRun] = useState(null);
  const [logs, setLogs] = useState([]);
  const [logStatusFilter, setLogStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);

  // Refresh tick — bumped manually or by the live poll while the run is in-progress.
  const [tick, setTick] = useState(0);
  const refresh = () => setTick((t) => t + 1);

  useEffect(() => {
    let cancelled = false;
    const logParams = { limit: 200 };
    if (logStatusFilter) logParams.status = logStatusFilter;
    Promise.all([
      api.get(`/runs/${runId}`),
      api.get(`/runs/${runId}/logs`, { params: logParams }),
    ])
      .then(([runRes, logsRes]) => {
        if (cancelled) return;
        setRun(runRes.data);
        setLogs(logsRes.data || []);
      })
      .catch(() => {})
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [runId, tick, logStatusFilter]);

  // Poll every 1.5s while the run is pending/running so the user sees
  // case-by-case progress without hitting refresh. Stops on completion
  // or failure — both are terminal states.
  useEffect(() => {
    if (!run) return;
    if (run.status !== "pending" && run.status !== "running") return;
    const id = setInterval(refresh, 1500);
    return () => clearInterval(id);
  }, [run]);

  if (loading) return <Spinner />;
  if (!run) return <EmptyState message="Run not found" />;

  return (
    <div className="space-y-6">
      {/* Back link */}
      <div>
        <Link
          to="/runs"
          style={{ ...sans, fontSize: "13px", color: "var(--text-secondary)" }}
        >
          ← Back to Runs
        </Link>
      </div>

      {/* Run Summary */}
      <Card>
        <div
          className="flex items-start justify-between"
          style={{ marginBottom: "20px" }}
        >
          <div>
            <h2
              style={{
                ...sans,
                fontSize: "18px",
                fontWeight: 700,
                color: "var(--text-primary)",
                marginBottom: "4px",
              }}
            >
              {run.sequence_num != null && (
                <span style={{ color: "var(--text-muted)", marginRight: "8px", ...mono, fontSize: "14px" }}>
                  Run #{run.sequence_num}
                </span>
              )}
              {run.suite_name}
            </h2>
            <p
              style={{ ...mono, fontSize: "12px", color: "var(--text-muted)" }}
            >
              {run.model} via {run.provider}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <StatusBadge status={run.status} />
            <ScoreBadge score={run.score} />
            {run.regression_flagged && (
              <Badge variant="danger">REGRESSION</Badge>
            )}
            <button
              onClick={refresh}
              style={{
                ...sans,
                fontSize: "11px",
                background: "transparent",
                border: "1px solid var(--border)",
                borderRadius: "2px",
                padding: "4px 10px",
                color: "var(--text-secondary)",
                cursor: "pointer",
              }}
              title="Refresh"
            >
              ↻ Refresh
            </button>
          </div>
        </div>

        {/* Failed-run callout — surfaces the sanitized error message */}
        {run.status === "failed" && (
          <div
            style={{
              marginBottom: "16px",
              background: "rgba(255,68,68,0.08)",
              border: "1px solid rgba(255,68,68,0.3)",
              borderRadius: "2px",
              padding: "12px 14px",
            }}
          >
            <p
              style={{
                ...sans,
                fontSize: "12px",
                fontWeight: 600,
                color: "var(--accent-red)",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
                marginBottom: "6px",
              }}
            >
              Run failed
            </p>
            <pre
              style={{
                ...mono,
                fontSize: "12px",
                color: "var(--text-secondary)",
                whiteSpace: "pre-wrap",
                overflowWrap: "break-word",
                margin: 0,
              }}
            >
              {run.error_message || "(no error message recorded)"}
            </pre>
            <p
              style={{
                ...sans,
                fontSize: "11px",
                color: "var(--text-muted)",
                marginTop: "8px",
              }}
            >
              Cases that ran before the failure are preserved below — scroll
              down to inspect partial results and per-call logs.
            </p>
          </div>
        )}

        {/* Live progress bar — shows while the run is still executing */}
        {(run.status === "pending" || run.status === "running") &&
          run.total_prompts > 0 && (
            <div style={{ marginBottom: "16px" }}>
              <div className="flex items-center justify-between" style={{ marginBottom: "4px" }}>
                <span
                  style={{
                    ...sans,
                    fontSize: "11px",
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                  }}
                >
                  {run.status} — case {run.completed_count ?? 0} of {run.total_prompts}
                </span>
                <span style={{ ...mono, fontSize: "11px", color: "var(--text-muted)" }}>
                  {Math.round(
                    ((run.completed_count ?? 0) / run.total_prompts) * 100,
                  )}
                  %
                </span>
              </div>
              <div
                style={{
                  height: "4px",
                  background: "var(--bg-elevated)",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: "2px",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${Math.min(100, ((run.completed_count ?? 0) / run.total_prompts) * 100)}%`,
                    height: "100%",
                    background: "var(--accent-purple, #7c3aed)",
                    transition: "width 0.3s ease",
                  }}
                />
              </div>
            </div>
          )}

        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {[
            { label: "Rubric", value: run.scoring_rubric },
            { label: "Total Prompts", value: run.total_prompts },
            {
              label: "Passed",
              value: run.passed_count,
              color: "var(--accent-green)",
            },
            {
              label: "Failed",
              value: run.failed_count,
              color: "var(--accent-red)",
            },
            {
              label: "Gate",
              value: run.gate_passed ? "PASSED" : "FAILED",
              color: run.gate_passed
                ? "var(--accent-green)"
                : "var(--accent-red)",
            },
          ].map(({ label, value, color }) => (
            <div key={label}>
              <p
                style={{
                  ...sans,
                  fontSize: "11px",
                  color: "var(--text-muted)",
                  marginBottom: "4px",
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                }}
              >
                {label}
              </p>
              <p
                style={{
                  ...mono,
                  fontSize: "15px",
                  fontWeight: 600,
                  color: color || "var(--text-primary)",
                }}
              >
                {value ?? "—"}
              </p>
            </div>
          ))}
        </div>

        <div
          style={{
            marginTop: "16px",
            borderTop: "1px solid var(--border)",
            paddingTop: "12px",
          }}
        >
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div>
              <p
                style={{
                  ...sans,
                  fontSize: "11px",
                  color: "var(--text-muted)",
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  marginBottom: "4px",
                }}
              >
                Run ID
              </p>
              <p
                style={{
                  ...mono,
                  fontSize: "11px",
                  color: "var(--text-secondary)",
                }}
              >
                {run.run_id}
              </p>
            </div>
            {run.dataset_id && (
              <div>
                <p
                  style={{
                    ...sans,
                    fontSize: "11px",
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                    marginBottom: "4px",
                  }}
                >
                  Dataset ID
                </p>
                <p
                  style={{
                    ...mono,
                    fontSize: "11px",
                    color: "var(--text-secondary)",
                  }}
                >
                  {run.dataset_id}
                </p>
              </div>
            )}
            <div>
              <p
                style={{
                  ...sans,
                  fontSize: "11px",
                  color: "var(--text-muted)",
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  marginBottom: "4px",
                }}
              >
                Created
              </p>
              <p
                style={{
                  ...mono,
                  fontSize: "11px",
                  color: "var(--text-secondary)",
                }}
              >
                {new Date(run.created_at).toLocaleString()}
              </p>
            </div>
            {run.completed_at && (
              <div>
                <p
                  style={{
                    ...sans,
                    fontSize: "11px",
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.06em",
                    marginBottom: "4px",
                  }}
                >
                  Completed
                </p>
                <p
                  style={{
                    ...mono,
                    fontSize: "11px",
                    color: "var(--text-secondary)",
                  }}
                >
                  {new Date(run.completed_at).toLocaleString()}
                </p>
              </div>
            )}
          </div>
        </div>
      </Card>

      {/* Per-Prompt Results */}
      <div>
        <p
          style={{
            ...sans,
            fontSize: "13px",
            fontWeight: 600,
            color: "var(--text-primary)",
            marginBottom: "12px",
            textTransform: "uppercase",
            letterSpacing: "0.06em",
          }}
        >
          Per-Prompt Results ({run.results?.length ?? 0})
        </p>
        {!run.results || run.results.length === 0 ? (
          <EmptyState message="No prompt results" />
        ) : (
          <div className="space-y-3">
            {run.results.map((r, idx) => (
              <Card key={r.result_id} className="space-y-3">
                <div className="flex items-center justify-between">
                  <span
                    style={{
                      ...mono,
                      fontSize: "11px",
                      color: "var(--text-muted)",
                    }}
                  >
                    Case #{r.sequence_num ?? idx + 1}
                    {r.case_id && (
                      <span style={{ marginLeft: "8px", color: "var(--text-muted)" }}>
                        · {String(r.case_id).slice(0, 8)}
                      </span>
                    )}
                  </span>
                  <div className="flex items-center gap-2">
                    <ScoreBadge score={r.score} />
                    <Badge variant={r.passed ? "success" : "danger"}>
                      {r.passed ? "PASS" : "FAIL"}
                    </Badge>
                    {r.latency_ms > 0 && (
                      <span
                        style={{
                          ...mono,
                          fontSize: "11px",
                          color: "var(--text-muted)",
                        }}
                      >
                        {r.latency_ms.toFixed(0)}ms
                      </span>
                    )}
                  </div>
                </div>

                <div>
                  <p
                    style={{
                      ...sans,
                      fontSize: "11px",
                      color: "var(--text-muted)",
                      marginBottom: "6px",
                    }}
                  >
                    Prompt
                  </p>
                  <pre
                    style={{
                      ...mono,
                      fontSize: "12px",
                      color: "var(--text-primary)",
                      background: "var(--bg-elevated)",
                      border: "1px solid var(--border)",
                      borderRadius: "2px",
                      padding: "10px 12px",
                      whiteSpace: "pre-wrap",
                      overflowWrap: "break-word",
                    }}
                  >
                    {r.prompt}
                  </pre>
                </div>

                {r.expected_behavior && (
                  <div>
                    <p
                      style={{
                        ...sans,
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        marginBottom: "4px",
                      }}
                    >
                      Expected
                    </p>
                    <p
                      style={{
                        ...sans,
                        fontSize: "13px",
                        color: "var(--text-secondary)",
                      }}
                    >
                      {r.expected_behavior}
                    </p>
                  </div>
                )}

                {r.response && (
                  <div>
                    <p
                      style={{
                        ...sans,
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        marginBottom: "6px",
                      }}
                    >
                      Response
                    </p>
                    <pre
                      style={{
                        ...mono,
                        fontSize: "12px",
                        color: "var(--text-secondary)",
                        background: "var(--bg-elevated)",
                        border: "1px solid var(--border)",
                        borderRadius: "2px",
                        padding: "10px 12px",
                        whiteSpace: "pre-wrap",
                        overflowWrap: "break-word",
                        maxHeight: "200px",
                        overflowY: "auto",
                      }}
                    >
                      {r.response}
                    </pre>
                  </div>
                )}

                {r.guardrail_hits && r.guardrail_hits.length > 0 && (
                  <div>
                    <p
                      style={{
                        ...sans,
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        marginBottom: "6px",
                      }}
                    >
                      Guardrail Results
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {r.guardrail_hits.map((g, i) => (
                        <Badge
                          key={i}
                          variant={g.passed ? "success" : "danger"}
                        >
                          {g.check_name}: {g.passed ? "pass" : "fail"}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {r.tags && r.tags.length > 0 && (
                  <div className="flex gap-1 flex-wrap">
                    {r.tags.map((t) => (
                      <Badge key={t} variant="info">
                        {t}
                      </Badge>
                    ))}
                  </div>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* LLM Call Logs for this run */}
      <div>
        <div
          className="flex items-center justify-between"
          style={{ marginBottom: "12px" }}
        >
          <p
            style={{
              ...sans,
              fontSize: "13px",
              fontWeight: 600,
              color: "var(--text-primary)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
            }}
          >
            LLM Call Logs ({logs.length})
          </p>
          <div className="flex items-center gap-3">
            <select
              value={logStatusFilter}
              onChange={(e) => setLogStatusFilter(e.target.value)}
              className="sentinel-input"
              style={{ width: "auto", fontSize: "11px", padding: "4px 8px" }}
            >
              <option value="">All statuses</option>
              <option value="success">Success</option>
              <option value="guardrail_blocked">Guardrail blocked</option>
              <option value="provider_error">Provider error</option>
              <option value="timeout">Timeout</option>
            </select>
            <Link
              to={`/logs?run_id=${runId}`}
              style={{
                ...mono,
                fontSize: "11px",
                color: "var(--accent-blue)",
                textDecoration: "none",
              }}
            >
              View in Logs →
            </Link>
          </div>
        </div>

        {logs.length === 0 ? (
          <EmptyState message="No logs for this run" />
        ) : (
          <div
            style={{
              background: "var(--bg-surface)",
              border: "1px solid var(--border)",
              borderRadius: "2px",
              overflowX: "auto",
            }}
          >
            <table className="sentinel-table">
              <thead>
                <tr>
                  <th className="px-4">Model</th>
                  <th>Provider</th>
                  <th>Status</th>
                  <th>Latency</th>
                  <th>Tokens (in/out)</th>
                  <th>Cost</th>
                  <th>Score</th>
                  <th className="pr-4">Time</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <React.Fragment key={log.log_id}>
                  <tr>
                    <td className="px-4">
                      <span className="td-mono">{log.model}</span>
                    </td>
                    <td>
                      <span
                        style={{
                          ...sans,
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
                          ...mono,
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
                          ...mono,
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
                          ...mono,
                          fontSize: "12px",
                          color: "var(--accent-green)",
                        }}
                      >
                        ${log.cost_usd.toFixed(5)}
                      </span>
                    </td>
                    <td>
                      {log.eval_score != null ? (
                        <span
                          style={{
                            ...mono,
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
                    <td className="pr-4">
                      <span
                        style={{
                          ...mono,
                          fontSize: "11px",
                          color: "var(--text-muted)",
                        }}
                      >
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                    </td>
                  </tr>
                  {log.error_message && (
                    <tr>
                      <td colSpan={8} style={{ paddingLeft: "16px", paddingRight: "16px" }}>
                        <pre
                          style={{
                            ...mono,
                            fontSize: "11px",
                            color: "var(--accent-red)",
                            background: "rgba(255,68,68,0.06)",
                            border: "1px solid rgba(255,68,68,0.2)",
                            borderRadius: "2px",
                            padding: "8px 10px",
                            margin: "4px 0 10px",
                            whiteSpace: "pre-wrap",
                            overflowWrap: "break-word",
                          }}
                        >
                          {log.error_message}
                        </pre>
                      </td>
                    </tr>
                  )}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
