import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import ErrorBoundary from "../components/ErrorBoundary";
import GuidedTour from "../components/GuidedTour";
import LanguageSwitcher from "../components/LanguageSwitcher";
import QueryBar from "../components/QueryBar";
import ThemeToggle from "../components/ThemeToggle";
import TourToggle from "../components/TourToggle";
import { useQueryStore } from "../state/queryStore";
import { useTourStore } from "../state/tourStore";

interface NavTabConfig {
  to: string;
  key: "semantic" | "retrieval" | "corpus" | "evidence" | "provenance" | "answer";
  color: string;
  activeColor: string;
}

const NAV_TABS: NavTabConfig[] = [
  { to: "/semantic", key: "semantic", color: "text-demo-text-muted hover:text-demo-accent", activeColor: "text-demo-accent border-b-2 border-demo-accent" },
  { to: "/retrieval", key: "retrieval", color: "text-demo-text-muted hover:text-demo-accent-amber", activeColor: "text-demo-accent-amber border-b-2 border-demo-accent-amber" },
  { to: "/corpus", key: "corpus", color: "text-demo-text-muted hover:text-demo-accent-cyan", activeColor: "text-demo-accent-cyan border-b-2 border-demo-accent-cyan" },
  { to: "/evidence", key: "evidence", color: "text-demo-text-muted hover:text-demo-accent-green", activeColor: "text-demo-accent-green border-b-2 border-demo-accent-green" },
  { to: "/provenance", key: "provenance", color: "text-demo-text-muted hover:text-demo-accent-violet", activeColor: "text-demo-accent-violet border-b-2 border-demo-accent-violet" },
  { to: "/answer", key: "answer", color: "text-demo-text-muted hover:text-demo-accent", activeColor: "text-demo-accent border-b-2 border-demo-accent" },
];

function MtsLogo({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 48 48"
      width="36"
      height="36"
      className={className}
      aria-label="МТС"
      role="img"
    >
      <rect width="48" height="48" rx="10" fill="#E30611" />
      <text
        x="24"
        y="32"
        fontFamily="MTS Sans, Roboto, system-ui, sans-serif"
        fontWeight="700"
        fontSize="16"
        fill="#ffffff"
        textAnchor="middle"
        letterSpacing="0.5"
      >
        МТС
      </text>
    </svg>
  );
}

export default function Layout() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { result, error, isLoading } = useQueryStore();
  const { hasVisited, markVisited, setGuidedMode, startTour, setNavigate } = useTourStore();

  useEffect(() => {
    setNavigate((path) => navigate(path));
  }, [navigate, setNavigate]);

  useEffect(() => {
    if (!hasVisited) {
      markVisited();
      setGuidedMode(true);
      startTour();
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex flex-col h-full min-h-screen bg-demo-bg">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <header className="bg-demo-surface border-b border-demo-border px-6 py-4 shrink-0">
        <div className="max-w-screen-2xl mx-auto">
          <div className="flex items-center gap-4 mb-4">
            <MtsLogo className="shrink-0" />
            <div>
              <h1 className="text-demo-xl font-bold text-demo-text tracking-tight">
                {t("common.appTitle")}
              </h1>
              <p className="text-xs text-demo-text-muted mt-0.5">
                {t("common.subtitle")}
              </p>
            </div>

            {/* Status indicators */}
            <div className="ml-auto flex items-center gap-3">
              {isLoading && (
                <span className="badge badge-accent animate-pulse">{t("common.running")}</span>
              )}
              {error && (
                <span className="badge badge-red" title={error}>
                  {t("common.error")}
                </span>
              )}
              {result && !isLoading && (
                <span className="badge badge-green">
                  {t("common.trace")}: {result.trace_id.slice(0, 8)}
                </span>
              )}
              {result && (
                <span className="badge bg-demo-muted/30 text-demo-text-muted">
                  {t("common.mode")}: {result.mode.replace(/_/g, " ")}
                </span>
              )}
              <LanguageSwitcher />
              <TourToggle />
              <ThemeToggle />
            </div>
          </div>

          {/* Query bar */}
          <QueryBar />
        </div>
      </header>

      {/* ── Navigation tabs ─────────────────────────────────────────────── */}
      <nav className="bg-demo-surface border-b border-demo-border px-6 shrink-0" data-tour="nav-tabs">
        <div className="max-w-screen-2xl mx-auto flex gap-0 overflow-x-auto">
          {NAV_TABS.map((tab) => (
            <NavLink
              key={tab.to}
              to={tab.to}
              title={t(`nav.${tab.key}.title`)}
              className={({ isActive }) =>
                [
                  "px-4 py-3 text-demo-sm font-medium whitespace-nowrap transition-colors duration-150",
                  isActive ? tab.activeColor : tab.color,
                ].join(" ")
              }
            >
              <span className="hidden sm:inline">{t(`nav.${tab.key}.label`)}</span>
              <span className="sm:hidden">{t(`nav.${tab.key}.shortLabel`)}</span>
            </NavLink>
          ))}
        </div>
      </nav>

      {/* ── Main content ────────────────────────────────────────────────── */}
      <main className="flex-1 overflow-auto px-6 py-5">
        <div className="max-w-screen-2xl mx-auto h-full">
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </div>
      </main>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      <footer className="bg-demo-surface border-t border-demo-border px-6 py-2 shrink-0">
        <div className="max-w-screen-2xl mx-auto flex items-center justify-end text-xs text-demo-text-muted">
          <span>{t("common.footerBackend")}</span>
        </div>
      </footer>

      <GuidedTour />
    </div>
  );
}
