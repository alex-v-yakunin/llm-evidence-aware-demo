import { NavLink, Outlet } from "react-router-dom";
import QueryBar from "../components/QueryBar";
import { useQueryStore } from "../state/queryStore";

interface NavTab {
  to: string;
  label: string;
  shortLabel: string;
  color: string;
  activeColor: string;
}

const NAV_TABS: NavTab[] = [
  {
    to: "/semantic",
    label: "Semantic Interpretation",
    shortLabel: "Semantic",
    color: "text-demo-text-muted hover:text-demo-accent",
    activeColor: "text-demo-accent border-b-2 border-demo-accent",
  },
  {
    to: "/retrieval",
    label: "Retrieval",
    shortLabel: "Retrieval",
    color: "text-demo-text-muted hover:text-demo-accent-amber",
    activeColor: "text-demo-accent-amber border-b-2 border-demo-accent-amber",
  },
  {
    to: "/corpus",
    label: "Corpus",
    shortLabel: "Corpus",
    color: "text-demo-text-muted hover:text-demo-accent-cyan",
    activeColor: "text-demo-accent-cyan border-b-2 border-demo-accent-cyan",
  },
  {
    to: "/evidence",
    label: "Evidence",
    shortLabel: "Evidence",
    color: "text-demo-text-muted hover:text-demo-accent-green",
    activeColor: "text-demo-accent-green border-b-2 border-demo-accent-green",
  },
  {
    to: "/provenance",
    label: "Provenance / Lineage",
    shortLabel: "Provenance",
    color: "text-demo-text-muted hover:text-demo-accent-violet",
    activeColor: "text-demo-accent-violet border-b-2 border-demo-accent-violet",
  },
  {
    to: "/answer",
    label: "Answer / Trace",
    shortLabel: "Answer",
    color: "text-demo-text-muted hover:text-demo-text",
    activeColor: "text-demo-text border-b-2 border-demo-text",
  },
];

export default function Layout() {
  const { result, error, isLoading } = useQueryStore();

  return (
    <div className="flex flex-col h-full min-h-screen bg-demo-bg">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <header className="bg-demo-surface border-b border-demo-border px-6 py-4 shrink-0">
        <div className="max-w-screen-2xl mx-auto">
          <div className="flex items-center gap-4 mb-4">
            <div>
              <h1 className="text-demo-xl font-bold text-demo-text tracking-tight">
                LLM Evidence-Aware Demo
              </h1>
              <p className="text-xs text-demo-text-muted mt-0.5">
                Vector · Graph · Hybrid · Semantic Model · Evidence · Provenance · Lineage · Trace
              </p>
            </div>

            {/* Status indicators */}
            <div className="ml-auto flex items-center gap-3">
              {isLoading && (
                <span className="badge badge-accent animate-pulse">Running...</span>
              )}
              {error && (
                <span className="badge badge-red" title={error}>
                  Error
                </span>
              )}
              {result && !isLoading && (
                <span className="badge badge-green">
                  Trace: {result.trace_id.slice(0, 8)}
                </span>
              )}
              {result && (
                <span className="badge bg-demo-muted/30 text-demo-text-muted">
                  Mode: {result.mode.replace(/_/g, " ")}
                </span>
              )}
            </div>
          </div>

          {/* Query bar */}
          <QueryBar />
        </div>
      </header>

      {/* ── Navigation tabs ─────────────────────────────────────────────── */}
      <nav className="bg-demo-surface border-b border-demo-border px-6 shrink-0">
        <div className="max-w-screen-2xl mx-auto flex gap-0 overflow-x-auto">
          {NAV_TABS.map((tab) => (
            <NavLink
              key={tab.to}
              to={tab.to}
              className={({ isActive }) =>
                [
                  "px-4 py-3 text-demo-sm font-medium whitespace-nowrap transition-colors duration-150",
                  isActive ? tab.activeColor : tab.color,
                ].join(" ")
              }
            >
              <span className="hidden sm:inline">{tab.label}</span>
              <span className="sm:hidden">{tab.shortLabel}</span>
            </NavLink>
          ))}
        </div>
      </nav>

      {/* ── Main content ────────────────────────────────────────────────── */}
      <main className="flex-1 overflow-auto px-6 py-5">
        <div className="max-w-screen-2xl mx-auto h-full">
          <Outlet />
        </div>
      </main>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      <footer className="bg-demo-surface border-t border-demo-border px-6 py-2 shrink-0">
        <div className="max-w-screen-2xl mx-auto flex items-center justify-between text-xs text-demo-text-muted">
          <span>Phase 11 — Query-to-Answer Orchestration</span>
          <span>Backend: localhost:8000 · Phoenix: localhost:6006</span>
        </div>
      </footer>
    </div>
  );
}
