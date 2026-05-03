import { clsx } from "clsx";

/* ── Card ───────────────────────────────────────────────────── */
export function Card({ children, className, style }) {
  return (
    <div
      className={clsx(className)}
      style={{
        background: "var(--bg-surface)",
        border: "1px solid var(--border)",
        borderRadius: "2px",
        padding: "24px",
        ...style,
      }}
    >
      {children}
    </div>
  );
}

/* ── SectionHeader ──────────────────────────────────────────── */
export function SectionHeader({ children }) {
  return (
    <div
      className="flex items-center gap-3"
      style={{
        fontFamily: "DM Sans, sans-serif",
        fontSize: "11px",
        color: "var(--text-muted)",
        textTransform: "uppercase",
        letterSpacing: "0.12em",
        fontWeight: 500,
      }}
    >
      <span>{children}</span>
      <div style={{ flex: 1, height: "1px", background: "var(--border)" }} />
    </div>
  );
}

/* ── Badge ──────────────────────────────────────────────────── */
const BADGE_COLORS = {
  success: {
    color: "var(--accent-green)",
    border: "rgba(34,197,94,0.3)",
    bg: "rgba(34,197,94,0.08)",
  },
  danger: {
    color: "var(--accent-red)",
    border: "rgba(255,68,68,0.3)",
    bg: "rgba(255,68,68,0.08)",
  },
  warning: {
    color: "var(--accent-amber)",
    border: "rgba(245,158,11,0.3)",
    bg: "rgba(245,158,11,0.08)",
  },
  info: {
    color: "var(--accent-blue)",
    border: "rgba(59,130,246,0.3)",
    bg: "rgba(59,130,246,0.08)",
  },
  default: {
    color: "var(--text-secondary)",
    border: "var(--border)",
    bg: "transparent",
  },
};

export function Badge({ variant = "default", children }) {
  const c = BADGE_COLORS[variant] || BADGE_COLORS.default;
  return (
    <span
      className="inline-flex items-center px-2 py-0.5"
      style={{
        fontFamily: "JetBrains Mono, monospace",
        fontSize: "11px",
        fontWeight: 500,
        borderRadius: "2px",
        border: `1px solid ${c.border}`,
        background: c.bg,
        color: c.color,
        letterSpacing: "0.02em",
        whiteSpace: "nowrap",
      }}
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
  const map = {
    high: "danger",
    critical: "danger",
    medium: "warning",
    low: "success",
  };
  return <Badge variant={map[severity] || "default"}>{severity}</Badge>;
}

/* ── Button ─────────────────────────────────────────────────── */
const BTN_VARIANTS = {
  primary: {
    background: "var(--accent-purple)",
    color: "#fff",
    border: "none",
  },
  secondary: {
    background: "transparent",
    color: "var(--text-secondary)",
    border: "1px solid var(--border)",
  },
  danger: { background: "var(--accent-red)", color: "#fff", border: "none" },
};

export function Button({
  children,
  variant = "primary",
  disabled,
  className,
  type,
  onClick,
  ...props
}) {
  const v = BTN_VARIANTS[variant] || BTN_VARIANTS.primary;
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={clsx("inline-flex items-center gap-2", className)}
      style={{
        fontFamily: "DM Sans, sans-serif",
        fontSize: "13px",
        fontWeight: 500,
        letterSpacing: "0.05em",
        textTransform: "uppercase",
        borderRadius: "2px",
        padding: "8px 16px",
        cursor: disabled ? "not-allowed" : "pointer",
        opacity: disabled ? 0.5 : 1,
        transition: "filter 0.15s",
        ...v,
      }}
      onMouseEnter={(e) => {
        if (!disabled) e.currentTarget.style.filter = "brightness(1.1)";
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.filter = "none";
      }}
      {...props}
    >
      {children}
    </button>
  );
}

/* ── Spinner ────────────────────────────────────────────────── */
export function Spinner() {
  return (
    <div className="flex items-center justify-center py-12">
      <div
        className="h-7 w-7 animate-spin rounded-full border-2"
        style={{
          borderColor: "var(--border)",
          borderTopColor: "var(--accent-purple)",
        }}
      />
    </div>
  );
}

/* ── EmptyState ─────────────────────────────────────────────── */
export function EmptyState({ message = "No data yet", hint }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-2">
      <svg
        width="16"
        height="16"
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        style={{ color: "var(--text-muted)" }}
      >
        <rect x="1.5" y="1.5" width="13" height="13" rx="1" />
        <path d="M5 8h6M8 5v6" />
      </svg>
      <p
        style={{
          fontFamily: "DM Sans, sans-serif",
          fontSize: "13px",
          color: "var(--text-muted)",
        }}
      >
        {message}
      </p>
      {hint && (
        <p
          style={{
            fontFamily: "DM Sans, sans-serif",
            fontSize: "11px",
            color: "var(--text-muted)",
          }}
        >
          {hint}
        </p>
      )}
    </div>
  );
}
