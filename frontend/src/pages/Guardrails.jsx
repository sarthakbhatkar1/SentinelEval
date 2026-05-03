import { useState } from "react";
import api from "../api/client";
import {
  Card,
  SectionHeader,
  Badge,
  SeverityBadge,
  Button,
} from "../components/ui";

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

  const toggleBtn = (active) => ({
    fontFamily: "DM Sans, sans-serif",
    fontSize: "13px",
    fontWeight: 500,
    borderRadius: "2px",
    padding: "7px 14px",
    border: active
      ? "1px solid var(--accent-purple)"
      : "1px solid var(--border)",
    background: "transparent",
    color: active ? "var(--accent-purple)" : "var(--text-secondary)",
    cursor: "pointer",
    transition: "all 0.15s",
  });

  return (
    <div className="max-w-3xl space-y-6">
      <div className="page-header">
        <h2>Guardrails Check</h2>
      </div>

      <Card className="space-y-5">
        <div>
          <label
            className="block mb-2"
            style={{
              fontFamily: "DM Sans, sans-serif",
              fontSize: "13px",
              color: "var(--text-secondary)",
            }}
          >
            Direction
          </label>
          <div className="flex gap-2">
            <button
              onClick={() => setDirection("input")}
              style={toggleBtn(direction === "input")}
            >
              Input (Pre-call)
            </button>
            <button
              onClick={() => setDirection("output")}
              style={toggleBtn(direction === "output")}
            >
              Output (Post-call)
            </button>
          </div>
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
            className="sentinel-textarea"
          />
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

        <Button onClick={handleCheck} disabled={loading || !text.trim()}>
          {loading ? "Checking..." : "Run Guardrail Check"}
        </Button>
      </Card>

      {result && (
        <div
          style={{
            background: "var(--bg-surface)",
            border: "1px solid var(--border)",
            borderRadius: "2px",
          }}
        >
          <div
            className="flex items-center gap-3 px-6 py-4"
            style={{ borderBottom: "1px solid var(--border-subtle)" }}
          >
            <SectionHeader>Results</SectionHeader>
            <Badge variant={result.all_passed ? "success" : "danger"}>
              {result.all_passed ? "ALL PASSED" : "CHECKS FAILED"}
            </Badge>
          </div>

          <div className="px-6 py-4 space-y-2">
            {result.results.map((r, i) => (
              <div
                key={i}
                className="flex items-start gap-3 px-4 py-3"
                style={{
                  background: "var(--bg-elevated)",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: "2px",
                }}
              >
                <div className="flex-shrink-0 mt-1">
                  <div
                    className="w-2.5 h-2.5 rounded-full"
                    style={{
                      background: r.passed
                        ? "var(--accent-green)"
                        : "var(--accent-red)",
                    }}
                  />
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <span
                      style={{
                        fontFamily: "DM Sans, sans-serif",
                        fontSize: "13px",
                        color: "var(--text-primary)",
                        fontWeight: 500,
                      }}
                    >
                      {r.check_name.replace(/_/g, " ")}
                    </span>
                    <Badge variant={r.passed ? "success" : "danger"}>
                      {r.passed ? "PASS" : "FAIL"}
                    </Badge>
                    <SeverityBadge severity={r.severity} />
                  </div>
                  <p
                    style={{
                      fontFamily: "DM Sans, sans-serif",
                      fontSize: "12px",
                      color: "var(--text-muted)",
                    }}
                  >
                    {r.reason}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
