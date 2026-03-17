import PlaceholderPanel from "../components/PlaceholderPanel";
import { useQueryStore, SupportStrength } from "../state/queryStore";

const SUPPORT_BADGE: Record<SupportStrength, string> = {
  strong_support: "badge-green",
  partial_support: "badge-amber",
  weak_support: "badge badge-amber opacity-70",
  unsupported: "badge-red",
};

const SUPPORT_LABEL: Record<SupportStrength, string> = {
  strong_support: "Strong",
  partial_support: "Partial",
  weak_support: "Weak",
  unsupported: "Unsupported",
};

export default function EvidenceView() {
  const { result } = useQueryStore();

  if (result && result.claims.length > 0) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-demo-2xl font-bold text-demo-accent-green">Evidence</h2>
          <span className="badge badge-green">Phase 0 stub</span>
        </div>

        <div className="space-y-3">
          {result.claims.map((claim) => (
            <div
              key={claim.claim_id}
              className="panel border-l-4 border-l-demo-accent-green/50"
            >
              <div className="flex items-start justify-between gap-3 mb-2">
                <p className="text-demo-base text-demo-text font-medium">{claim.claim_text}</p>
                <span className={`badge ${SUPPORT_BADGE[claim.support_strength]} shrink-0`}>
                  {SUPPORT_LABEL[claim.support_strength]}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-demo-text-muted font-mono">{claim.claim_id}</span>
                {claim.evidence_ids.length > 0 ? (
                  <div className="flex gap-1 flex-wrap">
                    {claim.evidence_ids.map((eid) => (
                      <span key={eid} className="badge badge-green text-xs">{eid}</span>
                    ))}
                  </div>
                ) : (
                  <span className="text-xs text-demo-text-muted">No evidence linked yet</span>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="panel text-demo-sm text-demo-text-muted">
          Full evidence bundles with chunk and relation references will be built in Phase 10.
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title="Evidence"
      phase="Phase 10"
      purpose="Shows claim-by-claim evidence support: what chunks and relations support each claim, support strength, and what claims are unsupported."
      accentColor="text-demo-accent-green"
      willShow={[
        "Each answer decomposed into individual claims",
        "Support strength per claim: strong / partial / weak / unsupported",
        "Source chunks linked to each claim",
        "Supporting graph relations per claim",
        "Provenance references for each evidence item",
        "Lineage references linking evidence back to source",
        "Unsupported claims highlighted for transparency",
      ]}
    />
  );
}
