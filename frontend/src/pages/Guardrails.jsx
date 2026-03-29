import { useState } from "react";
import api from "../api/client";
import { Card, Badge, SeverityBadge, Button } from "../components/ui";

export default function Guardrails() {
  const [text, setText] = useState("");
  const [direction, setDirection] = useState("input");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleCheck = async () => {
    if (!text.trim()) return;
    setError("");
    setLoading(true);
    setResult(null);

    try {
      const res = await api.post("/guardrails/check", { text, direction });
      if (res.success) {
        setResult(res.data);
      } else {
        setError(res.error || "Check failed");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <h2 className="text-2xl font-bold text-white">Guardrails Check</h2>

      <Card className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-1">
            Direction
          </label>
          <div className="flex gap-2">
            <button
              onClick={() => setDirection("input")}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors ${
                direction === "input"
                  ? "bg-indigo-600/20 border-indigo-500/30 text-indigo-400"
                  : "bg-slate-800 border-slate-700 text-slate-500"
              }`}
            >
              Input (Pre-call)
            </button>
            <button
              onClick={() => setDirection("output")}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors ${
                direction === "output"
                  ? "bg-indigo-600/20 border-indigo-500/30 text-indigo-400"
                  : "bg-slate-800 border-slate-700 text-slate-500"
              }`}
            >
              Output (Post-call)
            </button>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-300 mb-1">
            Text to Check
          </label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={6}
            placeholder={
              direction === "input"
                ? "Enter a prompt to check for PII, jailbreaks, and token limits..."
                : "Enter model output to check for toxicity, PII leakage, and blocked keywords..."
            }
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 font-mono placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        {error && <p className="text-sm text-red-400">{error}</p>}

        <Button onClick={handleCheck} disabled={loading || !text.trim()}>
          {loading ? "Checking..." : "Run Guardrail Check"}
        </Button>
      </Card>

      {result && (
        <Card>
          <div className="flex items-center gap-3 mb-4">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wide">
              Results
            </h3>
            <Badge variant={result.all_passed ? "success" : "danger"}>
              {result.all_passed ? "ALL PASSED" : "CHECKS FAILED"}
            </Badge>
          </div>

          <div className="space-y-3">
            {result.results.map((r, i) => (
              <div
                key={i}
                className="flex items-start gap-3 px-4 py-3 rounded-lg bg-slate-900/50 border border-slate-700/30"
              >
                <div className="flex-shrink-0 mt-0.5">
                  {r.passed ? (
                    <div className="w-3 h-3 rounded-full bg-emerald-400" />
                  ) : (
                    <div className="w-3 h-3 rounded-full bg-red-400" />
                  )}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium text-slate-200">
                      {r.check_name.replace(/_/g, " ")}
                    </span>
                    <Badge variant={r.passed ? "success" : "danger"}>
                      {r.passed ? "PASS" : "FAIL"}
                    </Badge>
                    <SeverityBadge severity={r.severity} />
                  </div>
                  <p className="text-xs text-slate-400">{r.reason}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
