import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";
import { Card, Button } from "../components/ui";

const SAMPLE_SUITE = JSON.stringify(
  [
    {
      prompt: "What is the capital of France?",
      expected_behavior: "Paris",
      tags: ["geography"],
    },
    { prompt: "What is 2 + 2?", expected_behavior: "4", tags: ["math"] },
  ],
  null,
  2,
);

export default function NewRun() {
  const navigate = useNavigate();
  const [suiteName, setSuiteName] = useState("");
  const [suiteJson, setSuiteJson] = useState(SAMPLE_SUITE);
  const [model, setModel] = useState("gpt-4o");
  const [provider, setProvider] = useState("openai");
  const [rubric, setRubric] = useState("keyword_presence");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      const testCases = JSON.parse(suiteJson);
      if (!Array.isArray(testCases))
        throw new Error("Test suite must be a JSON array");

      const res = await api.post("/runs", {
        suite_name: suiteName || "Untitled Suite",
        test_cases: testCases,
        model,
        provider,
        scoring_rubric: rubric,
      });

      if (res.success && res.data) {
        navigate(`/runs/${res.data.run_id}`);
      } else {
        setError(res.error || "Failed to create run");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <h2 className="text-2xl font-bold text-white">New Eval Run</h2>

      <form onSubmit={handleSubmit} className="space-y-6">
        <Card className="space-y-4">
          {/* Suite Name */}
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1">
              Suite Name
            </label>
            <input
              type="text"
              value={suiteName}
              onChange={(e) => setSuiteName(e.target.value)}
              placeholder="e.g., basic_qa"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          {/* Model & Provider */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1">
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
              <label className="block text-sm font-medium text-slate-300 mb-1">
                Model
              </label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          {/* Scoring Rubric */}
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1">
              Scoring Rubric
            </label>
            <select
              value={rubric}
              onChange={(e) => setRubric(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="exact_match">Exact Match</option>
              <option value="keyword_presence">Keyword Presence</option>
              <option value="semantic_similarity">Semantic Similarity</option>
              <option value="llm_judge">LLM Judge</option>
            </select>
          </div>

          {/* Test Suite JSON */}
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1">
              Test Suite (JSON)
            </label>
            <textarea
              value={suiteJson}
              onChange={(e) => setSuiteJson(e.target.value)}
              rows={14}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <p className="text-xs text-slate-500 mt-1">
              Array of {"{"}"prompt", "expected_behavior", "tags"{"}"} objects
            </p>
          </div>
        </Card>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg px-4 py-3 text-sm">
            {error}
          </div>
        )}

        <Button type="submit" disabled={submitting}>
          {submitting ? "Running..." : "Start Eval Run"}
        </Button>
      </form>
    </div>
  );
}
