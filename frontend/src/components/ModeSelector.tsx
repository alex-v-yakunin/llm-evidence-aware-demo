import clsx from "clsx";
import { useTranslation } from "react-i18next";
import { RETRIEVAL_MODES, RetrievalMode, useQueryStore } from "../state/queryStore";

interface ModeSelectorProps {
  disabled?: boolean;
}

const MODE_COLORS: Record<RetrievalMode, string> = {
  vector: "text-demo-accent-amber border-demo-accent-amber/40 hover:bg-demo-accent-amber/10",
  graph: "text-demo-accent-cyan border-demo-accent-cyan/40 hover:bg-demo-accent-cyan/10",
  hybrid: "text-demo-accent-green border-demo-accent-green/40 hover:bg-demo-accent-green/10",
  hybrid_with_semantic_model:
    "text-demo-accent border-demo-accent/40 hover:bg-demo-accent/10",
};

const MODE_COLORS_ACTIVE: Record<RetrievalMode, string> = {
  vector: "bg-demo-accent-amber/20 text-demo-accent-amber border-demo-accent-amber",
  graph: "bg-demo-accent-cyan/20 text-demo-accent-cyan border-demo-accent-cyan",
  hybrid: "bg-demo-accent-green/20 text-demo-accent-green border-demo-accent-green",
  hybrid_with_semantic_model: "bg-demo-accent/20 text-demo-accent border-demo-accent",
};

const MODE_I18N_KEY: Record<RetrievalMode, string> = {
  vector: "vector",
  graph: "graph",
  hybrid: "hybrid",
  hybrid_with_semantic_model: "hybrid_semantic",
};

export default function ModeSelector({ disabled = false }: ModeSelectorProps) {
  const { t } = useTranslation();
  const { mode, setMode } = useQueryStore();

  return (
    <div className="flex gap-2 flex-wrap">
      {RETRIEVAL_MODES.map(({ value }) => (
        <button
          key={value}
          onClick={() => setMode(value)}
          disabled={disabled}
          className={clsx(
            "px-3 py-1.5 rounded border text-sm font-medium transition-colors duration-150",
            "disabled:opacity-40 disabled:cursor-not-allowed",
            mode === value ? MODE_COLORS_ACTIVE[value] : MODE_COLORS[value]
          )}
          title={t(`modes.${MODE_I18N_KEY[value]}.title`)}
        >
          {t(`modes.${MODE_I18N_KEY[value]}.label`)}
        </button>
      ))}
    </div>
  );
}
