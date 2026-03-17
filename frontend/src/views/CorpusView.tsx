import { useState } from "react";
import PlaceholderPanel from "../components/PlaceholderPanel";

type CorpusViewMode = "embedding" | "graph";

export default function CorpusView() {
  const [viewMode, setViewMode] = useState<CorpusViewMode>("embedding");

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
        <PlaceholderPanel
          title="Embedding Map (UMAP)"
          phase="Phase 14"
          purpose="2D UMAP projection of all corpus chunks showing semantic proximity, query position, vector hits, and missed-but-relevant items."
          accentColor="text-demo-accent-cyan"
          willShow={[
            "All corpus chunks projected to 2D space via UMAP",
            "Current query marker in embedding space",
            "Top-k vector hits highlighted",
            "Missed-but-relevant items annotated",
            "Color encoding by source_color_group (document type)",
            "Hover metadata showing chunk ID, source, and demo_role",
            "Optional semantic concept group highlighting",
          ]}
        />
      ) : (
        <PlaceholderPanel
          title="Graph Map"
          phase="Phase 14"
          purpose="Cytoscape.js graph visualization showing nodes, edges, highlighted traversal paths, and evidence recovered in hybrid mode."
          accentColor="text-demo-accent-cyan"
          willShow={[
            "All graph nodes (documents, entities, concepts)",
            "All graph edges with relation type labels",
            "Highlighted traversal path for current query",
            "Evidence nodes recovered in hybrid mode (vs. missed in vector-only)",
            "Node color by document type",
            "Edge color by relation type",
            "Zoom, pan, and click-to-inspect interactions",
          ]}
        />
      )}
    </div>
  );
}
