import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../api/client";
import {
  Card,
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
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-white">Eval Runs</h2>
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
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
        >
          <option value="">All providers</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="azure">Azure</option>
          <option value="ollama">Ollama</option>
        </select>
      </div>

      <Card>
        {runs.length === 0 ? (
          <EmptyState message="No eval runs found" />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 uppercase">
                <th className="pb-3">Suite</th>
                <th className="pb-3">Model</th>
                <th className="pb-3">Provider</th>
                <th className="pb-3">Rubric</th>
                <th className="pb-3">Status</th>
                <th className="pb-3">Score</th>
                <th className="pb-3">Pass / Fail</th>
                <th className="pb-3">Regression</th>
                <th className="pb-3">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/50">
              {runs.map((r) => (
                <tr key={r.run_id} className="hover:bg-slate-800/30">
                  <td className="py-3">
                    <Link
                      to={`/runs/${r.run_id}`}
                      className="text-indigo-400 hover:text-indigo-300 font-medium"
                    >
                      {r.suite_name}
                    </Link>
                  </td>
                  <td className="py-3 font-mono text-xs text-slate-300">
                    {r.model}
                  </td>
                  <td className="py-3 text-slate-400">{r.provider}</td>
                  <td className="py-3">
                    <Badge>{r.scoring_rubric}</Badge>
                  </td>
                  <td className="py-3">
                    <StatusBadge status={r.status} />
                  </td>
                  <td className="py-3">
                    <ScoreBadge score={r.score} />
                  </td>
                  <td className="py-3 text-slate-300 font-mono text-xs">
                    <span className="text-emerald-400">{r.passed_count}</span>
                    {" / "}
                    <span className="text-red-400">{r.failed_count}</span>
                  </td>
                  <td className="py-3">
                    {r.regression_flagged ? (
                      <Badge variant="danger">REGRESSION</Badge>
                    ) : (
                      <span className="text-slate-600">—</span>
                    )}
                  </td>
                  <td className="py-3 text-slate-400 text-xs">
                    {new Date(r.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
