import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import api from "../api/client";
import {
  Card,
  ScoreBadge,
  StatusBadge,
  Spinner,
  EmptyState,
} from "../components/ui";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get("/dashboard"), api.get("/providers")])
      .then(([dash, prov]) => {
        setData(dash.data);
        setProviders(prov.data || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;
  if (!data) return <EmptyState message="Could not load dashboard" />;

  return (
    <div className="space-y-8">
      <h2 className="text-2xl font-bold text-white">Dashboard</h2>

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <p className="text-xs text-slate-400 uppercase tracking-wide">
            LLM Calls (24h)
          </p>
          <p className="text-3xl font-bold text-white mt-2">
            {data.total_calls_24h}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-slate-400 uppercase tracking-wide">
            Guardrail Blocks (24h)
          </p>
          <p className="text-3xl font-bold text-red-400 mt-2">
            {data.blocked_calls_24h}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-slate-400 uppercase tracking-wide">
            Guardrail Hit Rate
          </p>
          <p className="text-3xl font-bold text-amber-400 mt-2">
            {(data.guardrail_hit_rate_24h * 100).toFixed(1)}%
          </p>
        </Card>
        <Card>
          <p className="text-xs text-slate-400 uppercase tracking-wide">
            Total Cost
          </p>
          <p className="text-3xl font-bold text-emerald-400 mt-2">
            ${data.total_cost_usd.toFixed(4)}
          </p>
        </Card>
      </div>

      {/* Providers */}
      <Card>
        <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide mb-4">
          Active Providers
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {providers.map((p) => (
            <div
              key={p.name}
              className="flex items-center gap-2 px-3 py-2 bg-slate-900/50 rounded-lg border border-slate-700/50"
            >
              <div
                className={`w-2 h-2 rounded-full ${
                  p.available ? "bg-emerald-400" : "bg-slate-600"
                }`}
              />
              <span className="text-sm text-slate-300 font-medium">
                {p.name}
              </span>
              <span className="text-xs text-slate-500 ml-auto">
                {p.models.length} models
              </span>
            </div>
          ))}
        </div>
      </Card>

      {/* Latency Chart */}
      {data.avg_latency_by_provider.length > 0 && (
        <Card>
          <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide mb-4">
            Avg Latency by Provider
          </h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={data.avg_latency_by_provider}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="provider" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} unit="ms" />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1e293b",
                  border: "1px solid #334155",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Bar
                dataKey="avg_latency_ms"
                fill="#6366f1"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      )}

      {/* Recent Runs */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide">
            Recent Eval Runs
          </h3>
          <Link
            to="/runs"
            className="text-xs text-indigo-400 hover:text-indigo-300"
          >
            View all →
          </Link>
        </div>
        {data.recent_runs.length === 0 ? (
          <EmptyState message="No eval runs yet" />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 uppercase">
                <th className="pb-3">Suite</th>
                <th className="pb-3">Model</th>
                <th className="pb-3">Status</th>
                <th className="pb-3">Score</th>
                <th className="pb-3">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/50">
              {data.recent_runs.map((run) => (
                <tr key={run.run_id} className="hover:bg-slate-800/30">
                  <td className="py-3">
                    <Link
                      to={`/runs/${run.run_id}`}
                      className="text-indigo-400 hover:text-indigo-300"
                    >
                      {run.suite_name}
                    </Link>
                  </td>
                  <td className="py-3 font-mono text-xs text-slate-300">
                    {run.model}
                  </td>
                  <td className="py-3">
                    <StatusBadge status={run.status} />
                  </td>
                  <td className="py-3">
                    <ScoreBadge score={run.score} />
                  </td>
                  <td className="py-3 text-slate-400 text-xs">
                    {run.created_at
                      ? new Date(run.created_at).toLocaleString()
                      : "—"}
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
