import { clsx } from "clsx";

export function Card({ children, className }) {
  return (
    <div
      className={clsx(
        "bg-slate-800/50 border border-slate-700/50 rounded-xl p-6",
        className,
      )}
    >
      {children}
    </div>
  );
}

export function Badge({ variant = "default", children }) {
  const styles = {
    success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
    danger: "bg-red-500/10 text-red-400 border-red-500/20",
    warning: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    default: "bg-slate-500/10 text-slate-400 border-slate-500/20",
    info: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  };

  return (
    <span
      className={clsx(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border",
        styles[variant] || styles.default,
      )}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }) {
  const map = {
    completed: "success",
    running: "info",
    pending: "warning",
    failed: "danger",
  };
  return <Badge variant={map[status] || "default"}>{status}</Badge>;
}

export function ScoreBadge({ score }) {
  if (score === null || score === undefined) return <Badge>N/A</Badge>;
  const variant =
    score >= 0.8 ? "success" : score >= 0.5 ? "warning" : "danger";
  return <Badge variant={variant}>{(score * 100).toFixed(1)}%</Badge>;
}

export function SeverityBadge({ severity }) {
  const map = { high: "danger", medium: "warning", low: "success" };
  return <Badge variant={map[severity] || "default"}>{severity}</Badge>;
}

export function Button({
  children,
  variant = "primary",
  disabled,
  className,
  ...props
}) {
  const styles = {
    primary: "bg-indigo-600 hover:bg-indigo-500 text-white",
    secondary: "bg-slate-700 hover:bg-slate-600 text-slate-200",
    danger: "bg-red-600 hover:bg-red-500 text-white",
  };

  return (
    <button
      disabled={disabled}
      className={clsx(
        "px-4 py-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
        styles[variant],
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function Spinner() {
  return (
    <div className="flex items-center justify-center py-12">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-slate-600 border-t-indigo-400" />
    </div>
  );
}

export function EmptyState({ message = "No data yet" }) {
  return (
    <div className="flex items-center justify-center py-16 text-slate-500 text-sm">
      {message}
    </div>
  );
}
