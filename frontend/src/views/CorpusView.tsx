import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useQueryStore } from "../state/queryStore";
import CorpusDocumentsPanel from "./CorpusDocumentsPanel";
import CorpusSystemPanel from "./CorpusSystemPanel";
import EmbeddingMapPanel from "./EmbeddingMapPanel";
import GraphMapPanel from "./GraphMapPanel";

type CorpusViewMode = "embedding" | "graph" | "documents" | "system";

export default function CorpusView() {
  const { t } = useTranslation();
  const [viewMode, setViewMode] = useState<CorpusViewMode>("embedding");
  const result = useQueryStore((s) => s.result);

  const tabClass = (active: boolean) =>
    [
      "px-4 py-1.5 rounded border text-demo-sm font-medium transition-colors",
      active
        ? "bg-demo-text text-demo-bg border-demo-text"
        : "bg-demo-surface text-demo-text-muted border-demo-border hover:border-demo-muted hover:text-demo-text",
    ].join(" ");

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="flex items-center justify-between shrink-0 mb-4">
        <h2 className="text-demo-2xl font-bold text-demo-accent-cyan" title={t("corpus.titleTitle")}>{t("corpus.title")}</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setViewMode("embedding")}
            data-tour="corpus-embedding-btn"
            title={t("corpus.embeddingMapTitle")}
            className={tabClass(viewMode === "embedding")}
          >
            {t("corpus.embeddingMap")}
          </button>
          <button
            onClick={() => setViewMode("graph")}
            data-tour="corpus-graph-btn"
            title={t("corpus.graphMapTitle")}
            className={tabClass(viewMode === "graph")}
          >
            {t("corpus.graphMap")}
          </button>
          <button
            onClick={() => setViewMode("documents")}
            title={t("corpus.documentsTitle")}
            className={tabClass(viewMode === "documents")}
          >
            {t("corpus.documents")}
          </button>
          <button
            onClick={() => setViewMode("system")}
            data-tour="corpus-system-btn"
            title={t("corpus.systemTitle")}
            className={tabClass(viewMode === "system")}
          >
            {t("corpus.system")}
          </button>
        </div>
      </div>

      <div className="flex-1 min-h-0 flex flex-col">
        {viewMode === "embedding" ? (
          <div data-tour="corpus-umap" className="flex-1 min-h-0 flex flex-col">
            <EmbeddingMapPanel result={result} />
          </div>
        ) : viewMode === "graph" ? (
          <div data-tour="corpus-graph" className="flex-1 min-h-0 flex flex-col">
            <GraphMapPanel result={result} />
          </div>
        ) : viewMode === "documents" ? (
          <CorpusDocumentsPanel />
        ) : (
          <CorpusSystemPanel onSwitchToDocuments={() => setViewMode("documents")} />
        )}
      </div>
    </div>
  );
}
