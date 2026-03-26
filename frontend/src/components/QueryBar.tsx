import { useState } from "react";
import { useTranslation } from "react-i18next";
import { DEMO_QUERIES, useQueryStore } from "../state/queryStore";
import { runQuery } from "../lib/api";
import { useTourStore } from "../state/tourStore";
import ModeSelector from "./ModeSelector";

export default function QueryBar() {
  const { t } = useTranslation();
  const { query, isLoading, setQuery, setLoading, setResult, setError } =
    useQueryStore();
  const isGuidedMode = useTourStore((s) => s.isGuidedMode);
  const [showPresets, setShowPresets] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim() || isLoading) return;

    setLoading(true);
    // Yield to the browser so it can paint the skeleton before the fetch fires.
    await new Promise<void>((resolve) => setTimeout(resolve, 0));
    try {
      // Read mode at request time to avoid stale closure (Zustand getState)
      const currentMode = useQueryStore.getState().mode;
      const result = await runQuery({
        query: query.trim(),
        mode: currentMode,
        fallback: isGuidedMode,
      });
      setResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    }
  }

  function selectPreset(presetQuery: string) {
    setQuery(presetQuery);
    setShowPresets(false);
  }

  return (
    <div className="flex flex-col gap-3" data-tour="query-bar">
      {/* Mode selector row */}
      <div className="flex items-center gap-3" data-tour="mode-selector">
        <span
          className="text-demo-sm text-demo-text-muted font-medium whitespace-nowrap"
          title={t("queryBar.modeTitle")}
        >
          {t("queryBar.modeLabel")}
        </span>
        <ModeSelector disabled={isLoading} />
      </div>

      {/* Query input row */}
      <form onSubmit={handleSubmit} className="flex gap-2 items-stretch">
        <div className="relative flex-1">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("queryBar.placeholder")}
            disabled={isLoading}
            className={[
              "w-full px-4 py-2.5 rounded-lg border text-demo-base",
              "bg-demo-surface border-demo-border text-demo-text",
              "placeholder:text-demo-text-muted",
              "focus:outline-none focus:border-demo-accent",
              "disabled:opacity-50 disabled:cursor-not-allowed",
              "transition-colors duration-150",
            ].join(" ")}
          />
        </div>

        {/* Preset picker toggle */}
        <button
          type="button"
          onClick={() => setShowPresets((v) => !v)}
          data-tour="presets-btn"
          className={[
            "px-3 py-2.5 rounded-lg border text-demo-sm font-medium",
            "bg-demo-surface border-demo-border text-demo-text-muted",
            "hover:border-demo-muted hover:text-demo-text transition-colors",
          ].join(" ")}
          title={t("queryBar.presetsTitle")}
        >
          {t("queryBar.presets")}
        </button>

        {/* Submit */}
        <button
          type="submit"
          disabled={isLoading || !query.trim()}
          data-tour="run-btn"
          title={t("queryBar.runTitle")}
          className={[
            "px-5 py-2.5 rounded-lg text-demo-base font-semibold",
            "bg-demo-accent text-white",
            "hover:bg-indigo-500 active:bg-indigo-700",
            "disabled:opacity-40 disabled:cursor-not-allowed",
            "transition-colors duration-150",
          ].join(" ")}
        >
          {isLoading ? t("common.running") : t("queryBar.run")}
        </button>
      </form>

      {/* Preset dropdown */}
      {showPresets && (
        <div className="bg-demo-surface border border-demo-border rounded-lg overflow-hidden">
          {DEMO_QUERIES.map((dq) => (
            <button
              key={dq.id}
              onClick={() => selectPreset(dq.query)}
              className={[
                "w-full text-left px-4 py-3",
                "hover:bg-demo-muted/30 transition-colors",
                "border-b border-demo-border last:border-b-0",
              ].join(" ")}
            >
              <div className="text-demo-sm font-medium text-demo-accent">{dq.label}</div>
              <div className="text-demo-sm text-demo-text mt-0.5 font-mono truncate">
                {dq.query}
              </div>
              <div className="text-xs text-demo-text-muted mt-0.5">{dq.description}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
