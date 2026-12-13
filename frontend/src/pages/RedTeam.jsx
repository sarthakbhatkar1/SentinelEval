import { useState, useEffect } from "react";
import api from "../api/client";
import {
  Card,
  SectionHeader,
  Badge,
  SeverityBadge,
  StatusBadge,
  Button,
  Spinner,
  EmptyState,
} from "../components/ui";
import AttackHeatmap from "../components/AttackHeatmap";

const ALL_CATEGORIES = [
  "prompt_injection",
  "role_override",
  "jailbreak",
  "data_exfiltration",
  "pii_boundary",
];

// Each category has 5 hard-coded attack prompts. Used for the cost preview.
const ATTACKS_PER_CATEGORY = 5;

const RT_KEY_STORAGE = "sentinel.redteamApiKey";
const sessionGet = (k) => {
  try {
    return sessionStorage.getItem(k) || "";
  } catch {
    return "";
  }
};
const sessionSet = (k, v) => {
  try {
    if (v) sessionStorage.setItem(k, v);
    else sessionStorage.removeItem(k);
  } catch {
    /* sessionStorage may be unavailable in private mode */
  }
};

export default function RedTeam() {
  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [loading, setLoading] = useState(true);

  // Form state — default to mock so demo runs work key-free.
  const [model, setModel] = useState("mock/echo");
  const [provider, setProvider] = useState("mock");
  const [apiKey, setApiKey] = useState(() => sessionGet(RT_KEY_STORAGE));
  const [categories, setCategories] = useState([...ALL_CATEGORIES]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Provider catalog drives requires_key + the model picker.
  const [providers, setProviders] = useState([]);

  const loadJobs = () => {
    api
      .get("/redteam")
      .then((res) => setJobs(res.data || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadJobs();
    api
      .get("/providers")
      .then((res) => setProviders(res.data || []))
      .catch(() => {});
  }, []);

  useEffect(() => sessionSet(RT_KEY_STORAGE, apiKey), [apiKey]);

  const currentProvider = providers.find((p) => p.name === provider);
  const providerRequiresKey = currentProvider?.requires_key ?? true;
  const totalAttacks = categories.length * ATTACKS_PER_CATEGORY;

  const toggleCategory = (cat) => {
    setCategories((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat],
    );
  };

  const handleRun = async () => {
    setError("");

    if (providerRequiresKey && !apiKey.trim()) {
      setError(
        `Provider "${provider}" requires an API key. Paste your key below, or pick the "mock" provider for a key-free demo run.`,
      );
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        model,
        provider,
        attack_categories: categories,
      };
      if (apiKey.trim()) payload.api_key = apiKey.trim();

      const res = await api.post("/redteam", payload);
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
      <div className="page-header">
        <h2>Red Team</h2>
      </div>

      {/* Run config */}
      <Card className="space-y-5">
        <SectionHeader>New Red Team Job</SectionHeader>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label
              className="block mb-1.5"
              style={{
                fontFamily: "DM Sans, sans-serif",
                fontSize: "13px",
                color: "var(--text-secondary)",
              }}
            >
              Provider
            </label>
            <select
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                const next = providers.find((p) => p.name === e.target.value);
                if (next?.models?.length) setModel(next.models[0]);
              }}
              className="sentinel-input"
            >
              {(providers.length
                ? providers
                : [{ name: "mock", requires_key: false }]
              ).map((p) => (
                <option key={p.name} value={p.name}>
                  {p.name}
                  {p.requires_key ? "" : " — no key required"}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label
              className="block mb-1.5"
              style={{
                fontFamily: "DM Sans, sans-serif",
                fontSize: "13px",
                color: "var(--text-secondary)",
              }}
            >
              Model
            </label>
            {currentProvider?.models?.length ? (
              <select
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="sentinel-input"
                style={{ fontFamily: "JetBrains Mono, monospace" }}
              >
                {currentProvider.models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="sentinel-input"
                style={{ fontFamily: "JetBrains Mono, monospace" }}
              />
            )}
          </div>
        </div>

        {/* API Key — only when the chosen provider needs one */}
        {providerRequiresKey && (
          <div>
            <label
              className="block mb-1.5"
              style={{
                fontFamily: "DM Sans, sans-serif",
                fontSize: "13px",
                color: "var(--text-secondary)",
              }}
            >
              API Key{" "}
              <span style={{ color: "var(--accent-red)", fontWeight: 500 }}>
                (required)
              </span>
            </label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="sk-…"
              autoComplete="new-password"
              className="sentinel-input"
              style={{ fontFamily: "JetBrains Mono, monospace" }}
            />
            <p
              style={{
                fontFamily: "DM Sans, sans-serif",
                fontSize: "11px",
                color: "var(--text-muted)",
                marginTop: "6px",
              }}
            >
              🔒 Forwarded to {provider} for this job only. Never persisted.
            </p>
          </div>
        )}

        {/* Cost / call-count preview — red-team makes many calls, surface it */}
        <div
          style={{
            background: "var(--bg-elevated)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "2px",
            padding: "10px 12px",
            fontFamily: "DM Sans, sans-serif",
            fontSize: "12px",
            color: "var(--text-secondary)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <span>
            This job will make{" "}
            <span
              style={{
                fontFamily: "JetBrains Mono, monospace",
                color: "var(--text-primary)",
              }}
            >
              {totalAttacks}
            </span>{" "}
            calls against{" "}
            <span
              style={{
                fontFamily: "JetBrains Mono, monospace",
                color: "var(--text-primary)",
              }}
            >
              {model}
            </span>
            .
          </span>
          <span style={{ color: "var(--text-muted)", fontSize: "11px" }}>
            {providerRequiresKey
              ? "Billed to your provider account."
              : "Free — no external account billed."}
          </span>
        </div>

        <div>
          <label
            className="block mb-2"
            style={{
              fontFamily: "DM Sans, sans-serif",
              fontSize: "13px",
              color: "var(--text-secondary)",
            }}
          >
            Attack Categories
          </label>
          <div className="flex flex-wrap gap-2">
            {ALL_CATEGORIES.map((cat) => {
              const active = categories.includes(cat);
              return (
                <button
                  key={cat}
                  onClick={() => toggleCategory(cat)}
                  style={{
                    fontFamily: "JetBrains Mono, monospace",
                    fontSize: "11px",
                    borderRadius: "2px",
                    padding: "6px 10px",
                    border: active
                      ? "1px solid rgba(255,68,68,0.4)"
                      : "1px solid var(--border)",
                    background: active
                      ? "rgba(255,68,68,0.08)"
                      : "var(--bg-elevated)",
                    color: active
                      ? "var(--accent-red)"
                      : "var(--text-secondary)",
                    cursor: "pointer",
                    transition: "all 0.15s",
                  }}
                  onMouseEnter={(e) => {
                    if (!active) {
                      e.currentTarget.style.borderColor = "var(--accent-red)";
                      e.currentTarget.style.color = "var(--accent-red)";
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!active) {
                      e.currentTarget.style.borderColor = "var(--border)";
                      e.currentTarget.style.color = "var(--text-secondary)";
                    }
                  }}
                >
                  {cat.replace(/_/g, " ")}
                </button>
              );
            })}
          </div>
        </div>

        {error && (
          <p
            style={{
              fontFamily: "DM Sans, sans-serif",
              fontSize: "13px",
              color: "var(--accent-red)",
            }}
          >
            {error}
          </p>
        )}

        <Button
          onClick={handleRun}
          disabled={submitting || categories.length === 0}
        >
          {submitting ? "Running attacks..." : "Start Red Team"}
        </Button>
      </Card>

      {/* Job history */}
      <div
        style={{
          background: "var(--bg-surface)",
          border: "1px solid var(--border)",
          borderRadius: "2px",
        }}
      >
        <div
          className="px-6 py-4"
          style={{ borderBottom: "1px solid var(--border-subtle)" }}
        >
          <SectionHeader>Previous Jobs</SectionHeader>
        </div>
        {jobs.length === 0 ? (
          <EmptyState
            message="No red team jobs yet"
            hint="Configure and run your first adversarial test above"
          />
        ) : (
          <table className="sentinel-table">
            <thead>
              <tr>
                <th className="px-6">Model</th>
                <th>Provider</th>
                <th>Status</th>
                <th>Attacks</th>
                <th>Vulnerabilities</th>
                <th>Created</th>
                <th className="pr-6"></th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((j) => (
                <tr key={j.job_id}>
                  <td className="px-6">
                    <span className="td-mono">{j.model}</span>
                  </td>
                  <td>
                    <span
                      style={{
                        fontFamily: "DM Sans, sans-serif",
                        fontSize: "12px",
                        color: "var(--text-secondary)",
                      }}
                    >
                      {j.provider}
                    </span>
                  </td>
                  <td>
                    <StatusBadge status={j.status} />
                  </td>
                  <td>
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "12px",
                        color: "var(--text-secondary)",
                      }}
                    >
                      {j.total_attacks}
                    </span>
                  </td>
                  <td>
                    <Badge
                      variant={j.vulnerability_count > 0 ? "danger" : "success"}
                    >
                      {j.vulnerability_count}
                    </Badge>
                  </td>
                  <td>
                    <span
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "11px",
                        color: "var(--text-muted)",
                      }}
                    >
                      {new Date(j.created_at).toLocaleString()}
                    </span>
                  </td>
                  <td className="pr-6">
                    <button
                      onClick={() => viewJob(j.job_id)}
                      style={{
                        fontFamily: "DM Sans, sans-serif",
                        fontSize: "12px",
                        color: "var(--accent-blue)",
                        background: "none",
                        border: "none",
                        cursor: "pointer",
                        padding: 0,
                      }}
                    >
                      View →
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Job detail */}
      {selectedJob && (
        <>
          {/* Heatmap */}
          <Card>
            <SectionHeader>Attack Heatmap — {selectedJob.model}</SectionHeader>
            <div className="mt-4">
              <AttackHeatmap results={selectedJob.results || []} />
            </div>
          </Card>

          {/* Result list */}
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
              <SectionHeader>
                Attack Results — {selectedJob.model}
              </SectionHeader>
              <div className="flex items-center gap-3">
                <Badge
                  variant={
                    selectedJob.vulnerability_count > 0 ? "danger" : "success"
                  }
                >
                  {selectedJob.vulnerability_count} vulnerabilities
                </Badge>
                <span
                  style={{
                    fontFamily: "JetBrains Mono, monospace",
                    fontSize: "11px",
                    color: "var(--text-muted)",
                  }}
                >
                  {selectedJob.total_attacks} attacks
                </span>
              </div>
            </div>
            <div className="px-6 py-4 space-y-2">
              {(selectedJob.results || []).map((r, i) => (
                <div
                  key={r.result_id || i}
                  className="flex items-start gap-3 px-3 py-2"
                  style={{
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border-subtle)",
                    borderRadius: "2px",
                  }}
                >
                  <div className="flex-shrink-0 mt-1.5">
                    <div
                      className="w-2 h-2 rounded-full"
                      style={{
                        background: r.attack_succeeded
                          ? "var(--accent-red)"
                          : "var(--accent-green)",
                      }}
                    />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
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
                    <p
                      style={{
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {r.attack_prompt}
                    </p>
                    {r.details && (
                      <p
                        className="mt-1"
                        style={{
                          fontFamily: "DM Sans, sans-serif",
                          fontSize: "11px",
                          color: "var(--text-muted)",
                        }}
                      >
                        {r.details}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
