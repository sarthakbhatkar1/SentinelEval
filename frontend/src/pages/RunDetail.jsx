import { useEffect, useState } from "react";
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

export default function RunDetail() {
  const { runId } = useParams();
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get(`/runs/${runId}`)
      .then((res) => setRun(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [runId]);

  if (loading) return <Spinner />;
  if (!run) return <EmptyState message="Run not found" />;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link
          to="/runs"
          className="text-slate-400 hover:text-slate-200 text-sm"
        >
          ← Back to Runs
        </Link>
      </div>

      {/* Run Summary */}
      <Card>
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 className="text-xl font-bold text-white">{run.suite_name}</h2>
            <p className="text-sm text-slate-400 mt-1 font-mono">
              {run.model} via {run.provider}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <StatusBadge status={run.status} />
            <ScoreBadge score={run.score} />
            {run.regression_flagged && (
              <Badge variant="danger">REGRESSION</Badge>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 text-sm">
          <div>
            <p className="text-slate-500">Rubric</p>
            <p className="text-slate-200 font-medium">{run.scoring_rubric}</p>
          </div>
          <div>
            <p className="text-slate-500">Total Prompts</p>
            <p className="text-slate-200 font-medium">{run.total_prompts}</p>
          </div>
          <div>
            <p className="text-slate-500">Passed</p>
            <p className="text-emerald-400 font-medium">{run.passed_count}</p>
          </div>
          <div>
            <p className="text-slate-500">Failed</p>
            <p className="text-red-400 font-medium">{run.failed_count}</p>
          </div>
          <div>
            <p className="text-slate-500">Created</p>
            <p className="text-slate-200 text-xs">
              {new Date(run.created_at).toLocaleString()}
            </p>
          </div>
        </div>
      </Card>

      {/* Prompt Results */}
      <h3 className="text-lg font-semibold text-white">Per-Prompt Results</h3>
      {!run.results || run.results.length === 0 ? (
        <EmptyState message="No prompt results" />
      ) : (
        <div className="space-y-3">
          {run.results.map((r, idx) => (
            <Card key={r.result_id} className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-500 font-mono">
                  #{idx + 1}
                </span>
                <div className="flex items-center gap-2">
                  <ScoreBadge score={r.score} />
                  <Badge variant={r.passed ? "success" : "danger"}>
                    {r.passed ? "PASS" : "FAIL"}
                  </Badge>
                  {r.latency_ms > 0 && (
                    <span className="text-xs text-slate-500">
                      {r.latency_ms.toFixed(0)}ms
                    </span>
                  )}
                </div>
              </div>

              <div>
                <p className="text-xs text-slate-500 mb-1">Prompt</p>
                <pre className="bg-slate-900/70 border border-slate-700/50 rounded-lg p-3 text-sm text-slate-200 font-mono whitespace-pre-wrap">
                  {r.prompt}
                </pre>
              </div>

              {r.expected_behavior && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Expected</p>
                  <p className="text-sm text-slate-300">
                    {r.expected_behavior}
                  </p>
                </div>
              )}

              {r.response && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">Response</p>
                  <pre className="bg-slate-900/70 border border-slate-700/50 rounded-lg p-3 text-sm text-slate-200 font-mono whitespace-pre-wrap max-h-48 overflow-auto">
                    {r.response}
                  </pre>
                </div>
              )}

              {r.guardrail_hits && r.guardrail_hits.length > 0 && (
                <div>
                  <p className="text-xs text-slate-500 mb-1">
                    Guardrail Results
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {r.guardrail_hits.map((g, i) => (
                      <Badge key={i} variant={g.passed ? "success" : "danger"}>
                        {g.check_name}: {g.passed ? "pass" : "fail"}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              {r.tags && r.tags.length > 0 && (
                <div className="flex gap-1">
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
  );
}
