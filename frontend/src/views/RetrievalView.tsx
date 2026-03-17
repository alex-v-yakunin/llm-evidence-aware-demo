import PlaceholderPanel from "../components/PlaceholderPanel";
import { useQueryStore } from "../state/queryStore";

export default function RetrievalView() {
  const { result } = useQueryStore();

  if (result) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-demo-2xl font-bold text-demo-accent-amber">Retrieval</h2>
          <span className="badge badge-amber">Phase 0 stub</span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Retrieved candidates */}
          <div className="panel">
            <p className="panel-title text-demo-accent-amber">
              Retrieved Candidates ({result.retrieved_candidates.length})
            </p>
            <div className="space-y-2">
              {result.retrieved_candidates.map((c) => (
                <div
                  key={c.id}
                  className="bg-demo-bg/50 rounded p-3 border border-demo-border"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-mono text-demo-text-muted">{c.id}</span>
                    {c.score !== undefined && (
                      <span className="badge badge-amber">{c.score.toFixed(2)}</span>
                    )}
                  </div>
                  <p className="text-demo-sm text-demo-text">{c.text}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Selected context */}
          <div className="panel">
            <p className="panel-title text-demo-accent-green">
              Selected Context ({result.selected_context.length})
            </p>
            <div className="space-y-2">
              {result.selected_context.map((c) => (
                <div
                  key={c.id}
                  className="bg-demo-bg/50 rounded p-3 border border-demo-accent-green/30"
                >
                  <span className="text-xs font-mono text-demo-text-muted block mb-1">
                    {c.id}
                  </span>
                  <p className="text-demo-sm text-demo-text">{c.text}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Excluded relevant items */}
          <div className="panel">
            <p className="panel-title text-demo-accent-red">
              Excluded / Missed ({result.excluded_relevant_items.length})
            </p>
            <div className="space-y-2">
              {result.excluded_relevant_items.map((item) => (
                <div
                  key={item.id}
                  className="bg-demo-bg/50 rounded p-3 border border-demo-accent-red/30"
                >
                  <span className="text-xs font-mono text-demo-text-muted block mb-1">
                    {item.id}
                  </span>
                  <p className="text-demo-sm text-demo-accent-red">{item.reason}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="panel">
          <p className="text-demo-sm text-demo-text-muted">
            Mode: <span className="font-mono text-demo-accent">{result.mode}</span>
            {" · "}
            Full retrieval comparison (vector vs. graph vs. hybrid) will be visible in Phase 9.
          </p>
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title="Retrieval"
      phase="Phases 7–9"
      purpose="Shows what was retrieved in each mode: vector similarity hits, graph-expanded hits, the final packed context, and items that were excluded or missed."
      accentColor="text-demo-accent-amber"
      willShow={[
        "Vector similarity hits with scores and rank order",
        "Graph-expanded hits with traversal path",
        "Final packed context after reranking",
        "Excluded relevant items (key for showing mode differences)",
        "Side-by-side comparison across vector / graph / hybrid modes",
        "Semantic interpretation influence on seed selection",
      ]}
    />
  );
}
