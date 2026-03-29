import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Runs from "./pages/Runs";
import RunDetail from "./pages/RunDetail";
import NewRun from "./pages/NewRun";
import RedTeam from "./pages/RedTeam";
import Guardrails from "./pages/Guardrails";
import Logs from "./pages/Logs";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/runs" element={<Runs />} />
        <Route path="/runs/new" element={<NewRun />} />
        <Route path="/runs/:runId" element={<RunDetail />} />
        <Route path="/redteam" element={<RedTeam />} />
        <Route path="/guardrails" element={<Guardrails />} />
        <Route path="/logs" element={<Logs />} />
      </Route>
    </Routes>
  );
}
