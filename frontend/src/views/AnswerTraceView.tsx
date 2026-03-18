import PlaceholderPanel from "../components/PlaceholderPanel";
import type { SupportStrength } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

const SUPPORT_BADGE: Record<SupportStrength, string> = {
  strong_support: "badge-green",
  partial_support: "badge-amber",
  weak_support: "badge bg-demo-accent-amber/10 text-demo-accent-amber",
  unsupported: "badge-red",
};

export default function AnswerTraceView() {
  const { result } = useQueryStore();

  if (result) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-demo-2xl font-bold text-demo-text">Answer / Trace</h2>
          <div className="flex gap-2 flex-wrap">
            <span className="badge bg-demo-muted/30 text-demo-text-muted font-mono text-xs">
              {result.trace_id}
            </span>
            <span className="badge badge-accent">Phase {result.phase}</span>
          </div>
        </div>

        {/* Answer text */}
        <div className="panel border-l-4 border-l-demo-accent/60">
          <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
            Answer
          </p>
          <p className="text-demo-lg text-demo-text leading-relaxed">{result.answer_text}</p>
        </div>

        {/* Phase note */}
        {result.note && (
          <div className="panel bg-demo-accent/5 border-demo-accent/20">
            <p className="text-demo-sm text-demo-accent">{result.note}</p>
          </div>
        )}

        {/* Claims */}
        {result.claims.length > 0 && (
          <div className="panel">
            <p className="panel-title">
              Claims ({result.claims.length})
            </p>
            <div className="space-y-2">
              {result.claims.map((claim) => (
                <div
                  key={claim.claim_id}
                  className="flex items-start gap-3 text-demo-sm text-demo-text bg-demo-bg/50 rounded p-3 border border-demo-border"
                >
                  <span className="font-mono text-demo-text-muted shrink-0 text-xs mt-0.5">
                    {claim.claim_id}
                  </span>
                  <span className="flex-1 leading-snug">{claim.claim_text}</span>
                  <span
                    className={`badge shrink-0 ml-auto ${SUPPORT_BADGE[claim.support_strength]}`}
                  >
                    {claim.support_strength.replace(/_/g, " ")}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Execution trace placeholder — Phase 12 */}
        <div className="panel border-demo-border/50">
          <p className="panel-title text-demo-text-muted">Execution Trace</p>
          <p className="text-demo-sm text-demo-text-muted">
            Step-by-step execution trace will be visible in Phase 12. Each span (semantic
            interpretation, vector retrieval, graph expansion, reranking, evidence assembly)
            will appear here with latency and key metadata.
          </p>
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title="Answer / Trace"
      phase="Phases 11–12"
      purpose="Shows the final answer with its claims, the full execution trace step by step, and which evidence was excluded or missed in the current mode."
      accentColor="text-demo-text"
      willShow={[
        "Final answer text assembled from claim support",
        "Answer decomposed into individual verifiable claims",
        "Support strength per claim across retrieval modes",
        "Execution trace: query → semantic → retrieval → evidence → answer (Phase 12)",
        "Excluded / missed evidence items",
      ]}
    />
  );
}
