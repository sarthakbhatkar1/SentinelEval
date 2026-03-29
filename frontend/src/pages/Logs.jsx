import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api from "../api/client";
import {
  Card,
  Badge,
  StatusBadge,
  Spinner,
  EmptyState,
} from "../components/ui";

export default function Logs() {
  const [logs, setLogs] = useState([]);
  const [meta, setMeta] = useState({});
  const [loading, setLoading] = useState(true);
  const [searchParams, setSearchParams] = useSearchParams();

  const model = searchParams.get("model") || "";
  const provider = searchParams.get("provider") || "";
  const status = searchParams.get("status") || "";
  const page = parseInt(searchParams.get("page") || "1", 10);
  const limit = 50;

  useEffect(() => {
    setLoading(true);
    const params = { limit, offset: (page - 1) * limit };
    if (model) params.model = model;
    if (provider) params.provider = provider;
    if (status) params.status = status;

    api
      .get("/logs", { params })
      .then((res) => {
        setLogs(res.data || []);
        setMeta(res.meta || {});
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [model, provider, status, page]);

  const setParam = (key, value) => {
    value ? searchParams.set(key, value) : searchParams.delete(key);
    searchParams.delete("page");
    setSearchParams(searchParams);
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">LLM Call Logs</h2>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <select
          value={provider}
          onChange={(e) => setParam("provider", e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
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
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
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
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-300 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      <Card>
        {logs.length === 0 ? (
          <EmptyState message="No logs found" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-slate-500 uppercase">
                    <th className="pb-3">Model</th>
                    <th className="pb-3">Provider</th>
                    <th className="pb-3">Status</th>
                    <th className="pb-3">Latency</th>
                    <th className="pb-3">Tokens (in/out)</th>
                    <th className="pb-3">Cost</th>
                    <th className="pb-3">Score</th>
                    <th className="pb-3">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-700/50">
                  {logs.map((log) => (
                    <tr key={log.log_id} className="hover:bg-slate-800/30">
                      <td className="py-2 font-mono text-xs text-slate-300">
                        {log.model}
                      </td>
                      <td className="py-2 text-slate-400">{log.provider}</td>
                      <td className="py-2">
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
                      <td className="py-2 text-slate-300 font-mono text-xs">
                        {log.latency_ms.toFixed(0)}ms
                      </td>
                      <td className="py-2 font-mono text-xs text-slate-400">
                        {log.input_tokens} / {log.output_tokens}
                      </td>
                      <td className="py-2 text-slate-300 font-mono text-xs">
                        ${log.cost_usd.toFixed(5)}
                      </td>
                      <td className="py-2">
                        {log.eval_score !== null &&
                        log.eval_score !== undefined ? (
                          <span className="text-xs text-slate-300">
                            {(log.eval_score * 100).toFixed(1)}%
                          </span>
                        ) : (
                          <span className="text-slate-600">—</span>
                        )}
                      </td>
                      <td className="py-2 text-slate-400 text-xs">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between mt-4 pt-4 border-t border-slate-700/50">
              <p className="text-xs text-slate-500">
                Showing {logs.length} of {meta.total || "?"} logs
              </p>
              <div className="flex gap-2">
                <button
                  disabled={page <= 1}
                  onClick={() => {
                    searchParams.set("page", String(page - 1));
                    setSearchParams(searchParams);
                  }}
                  className="px-3 py-1 rounded bg-slate-800 text-xs text-slate-300 disabled:opacity-40"
                >
                  ← Prev
                </button>
                <span className="px-3 py-1 text-xs text-slate-400">
                  Page {page}
                </span>
                <button
                  disabled={logs.length < limit}
                  onClick={() => {
                    searchParams.set("page", String(page + 1));
                    setSearchParams(searchParams);
                  }}
                  className="px-3 py-1 rounded bg-slate-800 text-xs text-slate-300 disabled:opacity-40"
                >
                  Next →
                </button>
              </div>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
