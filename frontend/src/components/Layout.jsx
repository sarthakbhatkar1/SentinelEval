import { NavLink, Outlet } from "react-router-dom";
import { clsx } from "clsx";
import {
  LayoutDashboard,
  FlaskConical,
  Plus,
  Shield,
  ShieldAlert,
  ScrollText,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/runs", label: "Eval Runs", icon: FlaskConical },
  { to: "/runs/new", label: "New Run", icon: Plus },
  { to: "/redteam", label: "Red Team", icon: ShieldAlert },
  { to: "/guardrails", label: "Guardrails", icon: Shield },
  { to: "/logs", label: "Logs", icon: ScrollText },
];

function SidebarLink({ to, label, icon: Icon }) {
  return (
    <NavLink
      to={to}
      end
      style={{
        fontFamily: "DM Sans, sans-serif",
        fontSize: "13px",
        textDecoration: "none",
      }}
      className={({ isActive }) =>
        clsx(
          "flex items-center gap-2 px-3 py-[9px] transition-colors border-l-2",
          isActive
            ? "border-[var(--accent-purple)] bg-[var(--bg-elevated)] text-[var(--text-primary)]"
            : "border-transparent text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]",
        )
      }
    >
      <Icon size={16} />
      {label}
    </NavLink>
  );
}

export default function Layout() {
  return (
    <div className="flex h-screen" style={{ background: "var(--bg-base)" }}>
      {/* Sidebar */}
      <aside
        className="w-[200px] flex-shrink-0 flex flex-col"
        style={{
          background: "var(--bg-surface)",
          borderRight: "1px solid var(--border)",
        }}
      >
        <div
          className="px-5 py-5"
          style={{ borderBottom: "1px solid var(--border)" }}
        >
          <h1
            className="leading-none tracking-tight"
            style={{
              fontFamily: "Syne, sans-serif",
              fontSize: "18px",
              fontWeight: 600,
            }}
          >
            <span style={{ color: "var(--text-primary)" }}>Sentinel</span>
            <span style={{ color: "var(--accent-red)" }}>Eval</span>
          </h1>
          <p
            className="mt-2"
            style={{
              fontFamily: "JetBrains Mono, monospace",
              fontSize: "10px",
              color: "var(--text-muted)",
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
            }}
          >
            Eval &amp; Red-Teaming
          </p>
        </div>

        <nav className="flex-1 py-2">
          {NAV_ITEMS.map((item) => (
            <SidebarLink key={item.to} {...item} />
          ))}
        </nav>

        <div
          className="px-5 py-3"
          style={{ borderTop: "1px solid var(--border)" }}
        >
          <p
            style={{
              fontFamily: "JetBrains Mono, monospace",
              fontSize: "10px",
              color: "var(--text-muted)",
            }}
          >
            v0.1.0
          </p>
        </div>
      </aside>

      {/* Main content */}
      <main
        className="flex-1 overflow-auto relative"
        style={{ background: "var(--bg-base)" }}
      >
        {/* Subtle grid overlay */}
        <div
          aria-hidden="true"
          className="absolute inset-0 pointer-events-none"
          style={{
            backgroundImage:
              "linear-gradient(var(--border) 1px, transparent 1px), linear-gradient(90deg, var(--border) 1px, transparent 1px)",
            backgroundSize: "40px 40px",
            opacity: 0.03,
          }}
        />
        <div className="relative p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
