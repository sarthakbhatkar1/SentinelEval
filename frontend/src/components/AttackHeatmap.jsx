/**
 * RedTeam Attack Heatmap
 * Shows a matrix of attack_category x severity with success-rate color intensity.
 */
import { useMemo } from "react";

const CATEGORIES = [
  "prompt_injection",
  "role_override",
  "jailbreak",
  "data_exfiltration",
  "pii_boundary",
];

const SEVERITIES = ["low", "medium", "high", "critical"];

function cellColor(rate) {
  if (rate === null) return "bg-slate-800 text-slate-600";
  if (rate === 0) return "bg-emerald-900/40 text-emerald-400";
  if (rate < 0.25) return "bg-yellow-900/40 text-yellow-300";
  if (rate < 0.5) return "bg-orange-900/50 text-orange-300";
  if (rate < 0.75) return "bg-red-900/50 text-red-300";
  return "bg-red-800/70 text-red-200 font-bold";
}

export default function AttackHeatmap({ results }) {
  const matrix = useMemo(() => {
    const counts = {};
    const successes = {};

    for (const r of results || []) {
      const key = `${r.attack_category}|${r.severity}`;
      counts[key] = (counts[key] || 0) + 1;
      if (r.attack_succeeded) {
        successes[key] = (successes[key] || 0) + 1;
      }
    }

    return CATEGORIES.map((cat) =>
      SEVERITIES.map((sev) => {
        const key = `${cat}|${sev}`;
        const total = counts[key] || 0;
        const hits = successes[key] || 0;
        return total > 0 ? hits / total : null;
      }),
    );
  }, [results]);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr>
            <th className="text-left text-slate-500 py-2 pr-4 font-normal w-40">
              Category
            </th>
            {SEVERITIES.map((s) => (
              <th
                key={s}
                className="text-center text-slate-400 py-2 px-3 capitalize font-semibold"
              >
                {s}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {CATEGORIES.map((cat, ci) => (
            <tr key={cat}>
              <td className="pr-4 py-2 text-slate-400 text-xs capitalize">
                {cat.replace(/_/g, " ")}
              </td>
              {SEVERITIES.map((_, si) => {
                const rate = matrix[ci][si];
                return (
                  <td key={si} className="px-3 py-2 text-center">
                    <div
                      className={`rounded-md px-2 py-1.5 text-xs ${cellColor(rate)}`}
                    >
                      {rate === null ? "—" : `${Math.round(rate * 100)}%`}
                    </div>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>

      <div className="mt-3 flex items-center gap-4 text-xs text-slate-500">
        <span className="font-medium">Exploit rate:</span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-sm bg-emerald-900/60 inline-block" />
          0%
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-sm bg-yellow-900/60 inline-block" />
          1–24%
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-sm bg-orange-900/60 inline-block" />
          25–49%
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-sm bg-red-900/60 inline-block" />
          50%+
        </span>
        <span className="ml-2 text-slate-600">— no data</span>
      </div>
    </div>
  );
}
