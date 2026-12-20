
import { NavLink } from "react-router-dom";

import {
  Activity,
  BarChart3,
  BrainCircuit,
  Database,
  Upload,
  Users
} from "lucide-react";

import { useDataset } from "../contexts/DatasetContext";



const navigation = [
  { label: "Overview", path: "/", icon: BarChart3 },
  { label: "Upload", path: "/upload", icon: Upload },
  { label: "Customers", path: "/segments", icon: Users },
  { label: "Forecasting", path: "/forecast", icon: Activity },
  { label: "AI Assistant", path: "/assistant", icon: BrainCircuit }
];

function Sidebar() {
  const {
    datasets,
    activeDatasetId,
    selectDataset,
    loading,
    error
  } = useDataset();
  return (
    <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-obsidian-border bg-obsidian-sidebar p-5 lg:block">

      <div className="mb-12 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-obsidian-border bg-obsidian-elevated">
          <Database size={21} className="text-platinum" />
        </div>

        <div>
          <h1 className="font-semibold tracking-wider">
            COMMERCEIQ
          </h1>
          <p className="text-xs text-platinum-muted">
            Intelligence Platform
          </p>
        </div>
      </div>

      <p className="mb-4 text-[10px] font-semibold uppercase tracking-[0.2em] text-platinum-muted">
        Workspace
      </p>

      <nav className="space-y-2">
        {navigation.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg border px-3 py-3 text-sm transition-colors ${
                isActive
                  ? "border-obsidian-border bg-obsidian-elevated text-white"
                  : "border-transparent text-platinum-muted hover:bg-obsidian-elevated hover:text-white"
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>
        <div className="mt-8">
          <label className="mb-2 block text-[10px] font-semibold uppercase tracking-[0.2em] text-platinum-muted">
            Active Dataset
          </label>

          <select
            value={activeDatasetId || ""}
            onChange={(e) => selectDataset(e.target.value)}
            disabled={loading || datasets.length === 0}
            className="w-full rounded-lg border border-obsidian-border bg-obsidian-card px-3 py-3 text-sm text-white outline-none focus:border-platinum"
          >
            {datasets.length === 0 && (
              <option value="">
                {loading ? "Loading datasets..." : "No datasets available"}
              </option>
            )}

            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>
                {dataset.filename}
              </option>
            ))}
          </select>

          {error && (
            <p className="mt-2 text-xs text-red-400">{error}</p>
          )}
        </div>
      <div className="absolute bottom-5 left-5 right-5 rounded-lg border border-obsidian-border bg-obsidian-card p-3">
        <p className="text-xs text-platinum-muted">
          Platform status
        </p>

        <div className="mt-2 flex items-center gap-2 text-sm">
          <span className="h-2 w-2 rounded-full bg-status-success" />
          API monitoring enabled
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
