import { useState } from "react";
import { useQueryStore } from "../state/queryStore";
import EmbeddingMapPanel from "./EmbeddingMapPanel";
import GraphMapPanel from "./GraphMapPanel";

type CorpusViewMode = "embedding" | "graph";

export default function CorpusView() {
  const [viewMode, setViewMode] = useState<CorpusViewMode>("embedding");
  const result = useQueryStore((s) => s.result);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-demo-2xl font-bold text-demo-accent-cyan">Corpus</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setViewMode("embedding")}
            className={[
              "px-4 py-1.5 rounded border text-demo-sm font-medium transition-colors",
              viewMode === "embedding"
                ? "bg-demo-accent-cyan/20 text-demo-accent-cyan border-demo-accent-cyan"
                : "text-demo-text-muted border-demo-border hover:border-demo-muted",
            ].join(" ")}
          >
            Embedding Map (UMAP)
          </button>
          <button
            onClick={() => setViewMode("graph")}
            className={[
              "px-4 py-1.5 rounded border text-demo-sm font-medium transition-colors",
              viewMode === "graph"
                ? "bg-demo-accent-cyan/20 text-demo-accent-cyan border-demo-accent-cyan"
                : "text-demo-text-muted border-demo-border hover:border-demo-muted",
            ].join(" ")}
          >
            Graph Map
          </button>
        </div>
      </div>

      {viewMode === "embedding" ? (
        <EmbeddingMapPanel result={result} />
      ) : (
        <GraphMapPanel result={result} />
      )}
    </div>
  );
}
