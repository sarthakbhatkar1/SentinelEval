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
      className={({ isActive }) =>
        clsx(
          "flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors",
          isActive
            ? "bg-indigo-600/20 text-indigo-400"
            : "text-slate-400 hover:bg-slate-800 hover:text-slate-200",
        )
      }
    >
      <Icon size={18} />
      {label}
    </NavLink>
  );
}

export default function Layout() {
  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-950 border-r border-slate-800 flex flex-col">
        <div className="px-6 py-5 border-b border-slate-800">
          <h1 className="text-xl font-bold text-white tracking-tight">
            Sentinel<span className="text-indigo-400">Eval</span>
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            LLM Evaluation & Red-Teaming
          </p>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => (
            <SidebarLink key={item.to} {...item} />
          ))}
        </nav>

        <div className="px-4 py-4 border-t border-slate-800">
          <p className="text-xs text-slate-600">v0.1.0</p>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto bg-slate-900 p-8">
        <Outlet />
      </main>
    </div>
  );
}
