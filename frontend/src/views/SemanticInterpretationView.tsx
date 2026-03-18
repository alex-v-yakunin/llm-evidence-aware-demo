import PlaceholderPanel from "../components/PlaceholderPanel";
import { useQueryStore } from "../state/queryStore";

export default function SemanticInterpretationView() {
  const { result } = useQueryStore();
  const si = result?.semantic_interpretation;

  if (si) {
    return (
      <div className="panel space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-demo-2xl font-bold text-demo-accent">Semantic Interpretation</h2>
          <span className="badge badge-accent">Phase {result.phase}</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-demo-bg/50 rounded-lg p-4 border border-demo-border">
            <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
              Raw Query
            </p>
            <p className="text-demo-base font-mono text-demo-text">{si.raw_query}</p>
          </div>

          <div className="bg-demo-bg/50 rounded-lg p-4 border border-demo-border">
            <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
              Canonical Concepts
            </p>
            <div className="flex flex-wrap gap-2">
              {si.canonical_concepts.map((c) => (
                <span key={c} className="badge badge-accent">{c}</span>
              ))}
            </div>
          </div>

          <div className="bg-demo-bg/50 rounded-lg p-4 border border-demo-border">
            <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
              Resolved Aliases
            </p>
            {Object.entries(si.resolved_aliases).length === 0 ? (
              <p className="text-demo-sm text-demo-text-muted">None</p>
            ) : (
              <dl className="space-y-1">
                {Object.entries(si.resolved_aliases).map(([alias, canonical]) => (
                  <div key={alias} className="flex items-center gap-2 text-demo-sm">
                    <span className="font-mono text-demo-accent-amber">{alias}</span>
                    <span className="text-demo-text-muted">→</span>
                    <span className="font-mono text-demo-accent-green">{canonical}</span>
                  </div>
                ))}
              </dl>
            )}
          </div>

          <div className="bg-demo-bg/50 rounded-lg p-4 border border-demo-border">
            <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
              Semantic Warnings
            </p>
            {si.semantic_warnings.length === 0 ? (
              <p className="text-demo-sm text-demo-accent-green">No warnings</p>
            ) : (
              <ul className="space-y-1">
                {si.semantic_warnings.map((w, i) => (
                  <li key={i} className="flex gap-2 text-demo-sm text-demo-accent-amber">
                    <span>⚠</span>
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {si.interpretation_notes && (
          <div className="bg-demo-bg/50 rounded-lg p-4 border border-demo-border">
            <p className="text-demo-sm text-demo-text-muted mb-1 uppercase tracking-wider font-medium">
              Notes
            </p>
            <p className="text-demo-sm text-demo-text">{si.interpretation_notes}</p>
          </div>
        )}
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title="Semantic Interpretation"
      phase="Phase 6"
      purpose="Shows how the raw user query is mapped to canonical concepts, which entities and metrics are selected, and what ambiguity was resolved before retrieval begins."
      accentColor="text-demo-accent"
      willShow={[
        "Raw query text",
        "Canonical concepts matched from the semantic model",
        "Resolved aliases and synonym mappings",
        "Ambiguity warnings and resolution notes",
        "Interpretation priority and confidence",
        "Which canonical terms are passed to downstream retrieval",
      ]}
    />
  );
}
