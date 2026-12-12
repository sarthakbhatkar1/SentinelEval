import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import api from "../api/client";
import {
  Card,
  SectionHeader,
  ScoreBadge,
  StatusBadge,
  Spinner,
  EmptyState,
} from "../components/ui";

const PROVIDER_COLORS = {
  openai: "rgba(59, 130, 246, 0.75)",
  anthropic: "rgba(245, 158, 11, 0.60)",
  azure: "rgba(59, 130, 246, 0.75)",
  ollama: "rgba(34, 197, 94, 0.70)",
  databricks: "rgba(255, 68, 68, 0.70)",
};

const CHART_TOOLTIP_STYLE = {
  backgroundColor: "var(--bg-elevated)",
  border: "1px solid var(--border)",
  borderRadius: "2px",
  color: "var(--text-primary)",
  fontFamily: "JetBrains Mono, monospace",
  fontSize: "12px",
};

<<<<<<< Updated upstream
=======
// Recharts styles the tooltip in three layers: `contentStyle` (outer box),
// `labelStyle` (the bold header — typically the X-axis category), and
// `itemStyle` (each value line). The outer `color` doesn't cascade to
// the inner layers, so on a dark theme the value text was rendering in
// the bar's fill color which looked black against the elevated bg.
const CHART_TOOLTIP_LABEL_STYLE = {
  color: "var(--text-primary)",
  fontWeight: 600,
};
const CHART_TOOLTIP_ITEM_STYLE = {
  color: "var(--text-secondary)",
};

function buildProviderComparison(runs) {
  const stats = {};
  for (const r of runs) {
    if (r.score == null) continue;
    if (!stats[r.provider])
      stats[r.provider] = { total: 0, count: 0, passed: 0 };
    stats[r.provider].total += r.score;
    stats[r.provider].count += 1;
    if (r.gate_passed) stats[r.provider].passed += 1;
  }
  return Object.entries(stats).map(([provider, s]) => ({
    provider,
    avg_score: parseFloat((s.total / s.count).toFixed(4)),
    runs: s.count,
    pass_rate: parseFloat(((s.passed / s.count) * 100).toFixed(1)),
  }));
}

>>>>>>> Stashed changes
function StatCard({ label, value, accentColor }) {
  return (
    <div
      className="relative"
      style={{
        background: "var(--bg-surface)",
        border: "1px solid var(--border)",
        borderRadius: "2px",
      }}
    >
      <div
        className="absolute top-0 left-0 right-0 h-[3px]"
        style={{ background: accentColor, borderRadius: "2px 2px 0 0" }}
      />
      <div className="p-5 pt-6">
        <p
          className="uppercase"
          style={{
            fontFamily: "JetBrains Mono, monospace",
            fontSize: "10px",
            color: "var(--text-muted)",
            letterSpacing: "0.1em",
          }}
        >
          {label}
        </p>
        <p
          className="mt-2 leading-none"
          style={{
            fontFamily: "JetBrains Mono, monospace",
            fontSize: "32px",
            color: accentColor,
          }}
        >
          {value}
        </p>
      </div>
    </div>
  );
}

const WINDOWS = [
  ["24h", "24 hours"],
  ["7d", "7 days"],
  ["30d", "30 days"],
  ["all", "All time"],
];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [window, setWindow] = useState("all");

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.get("/dashboard", { params: { window } }),
      api.get("/providers"),
    ])
      .then(([dash, prov]) => {
        setData(dash.data);
        setProviders(prov.data || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [window]);

  if (loading && !data) return <Spinner />;
  if (!data) return <EmptyState message="Could not load dashboard" />;

  const totalCalls = data.total_calls ?? data.total_calls_24h ?? 0;
  const blockedCalls = data.blocked_calls ?? data.blocked_calls_24h ?? 0;
  const hitRate = data.guardrail_hit_rate ?? data.guardrail_hit_rate_24h ?? 0;
  const winLabel = data.window_label || window;

  return (
    <div className="space-y-8">
      {/* Page header + window selector */}
      <div
        className="page-header flex items-center justify-between"
        style={{ flexWrap: "wrap", gap: "12px" }}
      >
        <h2>Dashboard</h2>
        <div className="flex items-center gap-2">
          <span
            style={{
              fontFamily: "JetBrains Mono, monospace",
              fontSize: "11px",
              color: "var(--text-muted)",
              marginRight: "4px",
            }}
          >
            window:
          </span>
          {WINDOWS.map(([key, label]) => (
            <button
              key={key}
              onClick={() => setWindow(key)}
              style={{
                fontFamily: "JetBrains Mono, monospace",
                fontSize: "11px",
                padding: "5px 10px",
                borderRadius: "2px",
                border:
                  window === key
                    ? "1px solid var(--accent-purple)"
                    : "1px solid var(--border)",
                background:
                  window === key
                    ? "rgba(124,58,237,0.08)"
                    : "transparent",
                color:
                  window === key
                    ? "var(--accent-purple)"
                    : "var(--text-secondary)",
                cursor: "pointer",
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        <StatCard
          label={`LLM Calls (${winLabel})`}
          value={totalCalls}
          accentColor="var(--text-primary)"
        />
        <StatCard
          label={`Guardrail Blocks (${winLabel})`}
          value={blockedCalls}
          accentColor="var(--accent-red)"
        />
        <StatCard
          label="Guardrail Hit Rate"
          value={`${(hitRate * 100).toFixed(1)}%`}
          accentColor="var(--accent-amber)"
        />
        <StatCard
          label={`Cost (${winLabel})`}
          value={`$${(data.total_cost_usd ?? 0).toFixed(4)}`}
          accentColor="var(--accent-green)"
        />
        <StatCard
          label="Active Runs"
          value={data.active_runs ?? 0}
          accentColor="var(--accent-blue)"
        />
      </div>

      {/* Cost by provider (only shown if there's any non-zero cost) */}
      {(data.cost_by_provider || []).some((p) => p.cost_usd > 0) && (
        <Card>
          <SectionHeader>Cost by Provider ({winLabel})</SectionHeader>
          <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
            {data.cost_by_provider
              .filter((p) => p.cost_usd > 0)
              .map((p) => (
                <div
                  key={p.provider}
                  className="px-3 py-2"
                  style={{
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border)",
                    borderRadius: "2px",
                  }}
                >
                  <p
                    style={{
                      fontFamily: "DM Sans, sans-serif",
                      fontSize: "11px",
                      color: "var(--text-muted)",
                      textTransform: "capitalize",
                    }}
                  >
                    {p.provider}
                  </p>
                  <p
                    className="mt-1 leading-none"
                    style={{
                      fontFamily: "JetBrains Mono, monospace",
                      fontSize: "20px",
                      color: "var(--accent-green)",
                    }}
                  >
                    ${p.cost_usd.toFixed(4)}
                  </p>
                </div>
              ))}
          </div>
        </Card>
      )}

      {/* Active providers */}
      <div>
        <SectionHeader>Active Providers</SectionHeader>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
          {providers.map((p) => (
            <div
              key={p.name}
              className="flex items-center gap-2 px-3 py-2"
              style={{
                background: "var(--bg-elevated)",
                border: "1px solid var(--border)",
                borderRadius: "2px",
              }}
            >
              <div
                className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                style={{
                  background: p.available
                    ? "var(--accent-green)"
                    : "var(--text-muted)",
                }}
              />
              <span
                style={{
                  fontFamily: "DM Sans, sans-serif",
                  fontSize: "12px",
                  color: "var(--text-primary)",
                }}
              >
                {p.name}
              </span>
              <span
                className="ml-auto"
                style={{
                  fontFamily: "JetBrains Mono, monospace",
                  fontSize: "11px",
                  color: "var(--text-muted)",
                }}
              >
                {p.models.length}m
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Avg latency chart */}
      {data.avg_latency_by_provider.length > 0 && (
        <Card>
          <SectionHeader>Avg Latency by Provider</SectionHeader>
          <div className="mt-4">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={data.avg_latency_by_provider}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="var(--border)"
                  vertical={false}
                />
                <XAxis
                  dataKey="provider"
                  stroke="var(--text-muted)"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  stroke="var(--text-muted)"
                  fontSize={11}
                  unit="ms"
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE}
                  labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                  itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                  cursor={{ fill: "rgba(255,255,255,0.03)" }}
                  formatter={(v) => [`${v.toFixed?.(0) ?? v} ms`, "Avg Latency"]}
                />
                <Bar dataKey="avg_latency_ms" radius={[2, 2, 0, 0]}>
                  {data.avg_latency_by_provider.map((entry) => (
                    <Cell
                      key={entry.provider}
                      fill={
                        PROVIDER_COLORS[entry.provider] ?? "var(--accent-blue)"
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      {/* Provider score comparison — data comes from backend SQL aggregation over all runs */}
      {(data.provider_comparison?.length ?? 0) > 0 &&
        (() => {
          const comparison = data.provider_comparison;
          return (
            <Card>
              <SectionHeader>
                Provider Comparison — Avg Eval Score
              </SectionHeader>
              <div className="mt-4">
                <ResponsiveContainer width="100%" height={240}>
                  <BarChart data={comparison}>
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="var(--border)"
                      vertical={false}
                    />
                    <XAxis
                      dataKey="provider"
                      stroke="var(--text-muted)"
                      fontSize={11}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      stroke="var(--text-muted)"
                      fontSize={11}
                      domain={[0, 1]}
                      tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      formatter={(v, name) =>
                        name === "avg_score"
                          ? [`${(v * 100).toFixed(1)}%`, "Avg Score"]
                          : [v, name]
                      }
                      contentStyle={CHART_TOOLTIP_STYLE}
                      labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                      itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                      cursor={{ fill: "rgba(255,255,255,0.03)" }}
                    />
                    <Bar dataKey="avg_score" radius={[2, 2, 0, 0]}>
                      {comparison.map((entry) => (
                        <Cell
                          key={entry.provider}
                          fill={PROVIDER_COLORS[entry.provider] || "#7c3aed"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
                {comparison.map((p) => (
                  <div
                    key={p.provider}
                    className="px-3 py-2"
                    style={{
                      background: "var(--bg-elevated)",
                      border: "1px solid var(--border)",
                      borderRadius: "2px",
                    }}
                  >
                    <p
                      style={{
                        fontFamily: "DM Sans, sans-serif",
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        textTransform: "capitalize",
                      }}
                    >
                      {p.provider}
                    </p>
                    <p
                      className="mt-1 leading-none"
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "20px",
                        fontWeight: 500,
                        color: PROVIDER_COLORS[p.provider] || "#7c3aed",
                      }}
                    >
                      {(p.avg_score * 100).toFixed(1)}%
                    </p>
                    <p
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "10px",
                        color: "var(--text-muted)",
                        marginTop: "4px",
                      }}
                      title="Percentage of runs whose average score met the gate threshold (default 0.8). Not the same as run success — failed runs are excluded entirely."
                    >
                      {p.runs} {p.runs === 1 ? "run" : "runs"} ·{" "}
                      <span style={{ color: "var(--text-secondary)" }}>
                        gate:
                      </span>{" "}
                      {p.pass_rate}% passed
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          );
        })()}

      {/* Recent runs */}
      <div
        style={{
          background: "var(--bg-surface)",
          border: "1px solid var(--border)",
          borderRadius: "2px",
        }}
      >
        <div
          className="flex items-center justify-between px-6 py-4"
          style={{ borderBottom: "1px solid var(--border-subtle)" }}
        >
          <SectionHeader>Recent Eval Runs</SectionHeader>
          <Link
            to="/runs"
            style={{
              fontFamily: "DM Sans, sans-serif",
              fontSize: "12px",
              color: "var(--accent-blue)",
              textDecoration: "none",
            }}
          >
            View all →
          </Link>
        </div>
        {data.recent_runs.length === 0 ? (
          <EmptyState
            message="No eval runs yet"
            hint="Create your first eval run to get started"
          />
        ) : (
          <table className="sentinel-table">
            <thead>
              <tr>
                <th className="px-6">Suite</th>
                <th>Model</th>
                <th>Status</th>
                <th>Score</th>
                <th className="pr-6">Created</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_runs.map((run) => (
                <tr key={run.run_id}>
                  <td className="px-6">
                    <Link
                      to={`/runs/${run.run_id}`}
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--accent-blue)",
                        textDecoration: "none",
                      }}
                    >
                      {run.sequence_num != null && (
                        <span style={{ color: "var(--text-muted)", marginRight: "6px" }}>
                          #{run.sequence_num}
                        </span>
                      )}
                      {run.suite_name}
                    </Link>
                  </td>
                  <td>
                    <span className="td-mono">{run.model}</span>
                  </td>
                  <td>
                    <StatusBadge status={run.status} />
                  </td>
                  <td>
                    <ScoreBadge score={run.score} />
                  </td>
                  <td className="pr-6">
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "11px",
                        color: "var(--text-muted)",
                      }}
                    >
                      {run.created_at
                        ? new Date(run.created_at).toLocaleString()
                        : "—"}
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
