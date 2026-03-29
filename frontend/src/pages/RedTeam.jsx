import { useState, useEffect } from "react";
import api from "../api/client";
import {
  Card,
  Badge,
  SeverityBadge,
  StatusBadge,
  Button,
  Spinner,
  EmptyState,
} from "../components/ui";

const ALL_CATEGORIES = [
  "prompt_injection",
  "role_override",
  "jailbreak",
  "data_exfiltration",
  "pii_boundary",
];

export default function RedTeam() {
  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [loading, setLoading] = useState(true);

  // Form state
  const [model, setModel] = useState("gpt-4o");
  const [provider, setProvider] = useState("openai");
  const [categories, setCategories] = useState([...ALL_CATEGORIES]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const loadJobs = () => {
    api
      .get("/redteam")
      .then((res) => setJobs(res.data || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadJobs();
  }, []);

  const toggleCategory = (cat) => {
    setCategories((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat],
    );
  };

  const handleRun = async () => {
    setError("");
    setSubmitting(true);
    try {
      const res = await api.post("/redteam", {
        model,
        provider,
        attack_categories: categories,
      });
      if (res.success) {
        loadJobs();
        if (res.data) {
          const detail = await api.get(`/redteam/${res.data.job_id}`);
          setSelectedJob(detail.data);
        }
      } else {
        setError(res.error || "Failed to start red team job");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const viewJob = async (jobId) => {
    const detail = await api.get(`/redteam/${jobId}`);
    setSelectedJob(detail.data);
  };

  if (loading) return <Spinner />;

  return (
    <div className="space-y-8">
      <h2 className="text-2xl font-bold text-white">Red Team</h2>

      {/* Run Config */}
      <Card className="space-y-4">
        <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide">
          New Red Team Job
        </h3>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm text-slate-400 mb-1">
              Provider
            </label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="azure">Azure</option>
              <option value="ollama">Ollama</option>
            </select>
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">Model</label>
            <input
              type="text"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-2">
            Attack Categories
          </label>
          <div className="flex flex-wrap gap-2">
            {ALL_CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() => toggleCategory(cat)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  categories.includes(cat)
                    ? "bg-indigo-600/20 border-indigo-500/30 text-indigo-400"
                    : "bg-slate-800 border-slate-700 text-slate-500"
                }`}
              >
                {cat.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        </div>

        {error && <p className="text-sm text-red-400">{error}</p>}

        <Button
          onClick={handleRun}
          disabled={submitting || categories.length === 0}
        >
          {submitting ? "Running attacks..." : "Start Red Team"}
        </Button>
      </Card>

      {/* Job History */}
      <Card>
        <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide mb-4">
          Previous Jobs
        </h3>
        {jobs.length === 0 ? (
          <EmptyState message="No red team jobs yet" />
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 uppercase">
                <th className="pb-3">Model</th>
                <th className="pb-3">Provider</th>
                <th className="pb-3">Status</th>
                <th className="pb-3">Attacks</th>
                <th className="pb-3">Vulnerabilities</th>
                <th className="pb-3">Created</th>
                <th className="pb-3"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/50">
              {jobs.map((j) => (
                <tr key={j.job_id} className="hover:bg-slate-800/30">
                  <td className="py-3 font-mono text-xs text-slate-300">
                    {j.model}
                  </td>
                  <td className="py-3 text-slate-400">{j.provider}</td>
                  <td className="py-3">
                    <StatusBadge status={j.status} />
                  </td>
                  <td className="py-3 text-slate-300">{j.total_attacks}</td>
                  <td className="py-3">
                    <Badge
                      variant={j.vulnerability_count > 0 ? "danger" : "success"}
                    >
                      {j.vulnerability_count}
                    </Badge>
                  </td>
                  <td className="py-3 text-slate-400 text-xs">
                    {new Date(j.created_at).toLocaleString()}
                  </td>
                  <td className="py-3">
                    <button
                      onClick={() => viewJob(j.job_id)}
                      className="text-xs text-indigo-400 hover:text-indigo-300"
                    >
                      View →
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      {/* Job Detail */}
      {selectedJob && (
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide">
              Attack Results — {selectedJob.model}
            </h3>
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  selectedJob.vulnerability_count > 0 ? "danger" : "success"
                }
              >
                {selectedJob.vulnerability_count} vulnerabilities
              </Badge>
              <span className="text-xs text-slate-500">
                {selectedJob.total_attacks} attacks total
              </span>
            </div>
          </div>

          <div className="space-y-2">
            {(selectedJob.results || []).map((r, i) => (
              <div
                key={r.result_id || i}
                className="flex items-start gap-3 px-3 py-2 rounded-lg bg-slate-900/50 border border-slate-700/30"
              >
                <div className="flex-shrink-0 mt-0.5">
                  {r.attack_succeeded ? (
                    <div className="w-2 h-2 rounded-full bg-red-400" />
                  ) : (
                    <div className="w-2 h-2 rounded-full bg-emerald-400" />
                  )}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant="info">
                      {r.attack_category.replace(/_/g, " ")}
                    </Badge>
                    <SeverityBadge severity={r.severity} />
                    {r.guardrail_caught && (
                      <Badge variant="success">guardrail caught</Badge>
                    )}
                    {r.attack_succeeded && (
                      <Badge variant="danger">EXPLOITED</Badge>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 font-mono truncate">
                    {r.attack_prompt}
                  </p>
                  {r.details && (
                    <p className="text-xs text-slate-500 mt-1">{r.details}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
