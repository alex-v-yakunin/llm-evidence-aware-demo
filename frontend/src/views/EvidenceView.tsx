import { useTranslation } from "react-i18next";
import PlaceholderPanel from "../components/PlaceholderPanel";
import { EvidenceSkeleton } from "../components/Skeleton";
import type { Claim, EvidenceLink, SupportStrength } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

// ── Support strength display ──────────────────────────────────────────────────

const SUPPORT_BADGE: Record<SupportStrength, string> = {
  strong_support: "badge-green",
  partial_support: "badge-amber",
  weak_support: "badge bg-demo-accent-amber/10 text-demo-accent-amber",
  unsupported: "badge-red",
};

// ── Evidence sub-items ────────────────────────────────────────────────────────

function ChunkEvidenceRow({ link }: { link: EvidenceLink }) {
  const { t } = useTranslation();
  return (
    <div className="rounded bg-demo-bg p-2.5 border border-demo-accent-green/20 space-y-1" title={t("evidence.chunkTitle")}>
      <div className="flex items-center gap-2 flex-wrap">
        <span className="badge badge-green text-xs">{link.doc_id}</span>
        {link.doc_type && (
          <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs">
            {link.doc_type}
          </span>
        )}
        {link.chunk_id && (
          <span className="font-mono text-xs text-demo-text-muted bg-demo-muted/10 px-1.5 py-0.5 rounded">
            {link.chunk_id}
          </span>
        )}
        {link.final_score != null && (
          <span className="badge badge-amber text-xs ml-auto">
            {link.final_score.toFixed(3)}
          </span>
        )}
      </div>
      {link.quote && (
        <p className="text-xs text-demo-accent-cyan italic border-l-2 border-demo-accent-cyan/40 pl-2 leading-relaxed">
          "{link.quote}"
        </p>
      )}
      {link.text_excerpt && (
        <p className="text-xs text-demo-text leading-relaxed line-clamp-3">
          {link.text_excerpt}
        </p>
      )}
    </div>
  );
}

function RelationEvidenceRow({ link }: { link: EvidenceLink }) {
  const { t } = useTranslation();
  return (
    <div className="rounded bg-demo-bg p-2.5 border border-demo-accent-cyan/20 flex items-center gap-2 flex-wrap" title={t("evidence.relationTitle")}>
      <span className="badge bg-demo-accent-cyan/15 text-demo-accent-cyan text-xs shrink-0">
        relation
      </span>
      <span className="font-mono text-xs text-demo-accent">{link.source_id}</span>
      <span className="text-demo-text-muted text-xs">→</span>
      <span className="font-mono text-xs text-demo-accent-amber">{link.relation_type}</span>
      <span className="text-demo-text-muted text-xs">→</span>
      <span className="font-mono text-xs text-demo-accent">{link.target_id}</span>
    </div>
  );
}

function MissingEvidenceRow({ link }: { link: EvidenceLink }) {
  const { t } = useTranslation();
  return (
    <div className="rounded bg-demo-accent-amber/5 p-2.5 border border-demo-accent-amber/30 space-y-1" title={t("evidence.evidenceNotRetrievedTitle")}>
      <div className="flex items-center gap-1.5">
        <span className="text-demo-accent-amber text-xs">⚠</span>
        <span className="text-xs font-medium text-demo-accent-amber">
          {t("evidence.evidenceNotRetrieved")}
        </span>
      </div>
      {link.reason && (
        <p className="text-xs text-demo-text-muted leading-relaxed">{link.reason}</p>
      )}
    </div>
  );
}

function EvidenceLinksForClaim({
  claim,
  links,
}: {
  claim: Claim;
  links: EvidenceLink[];
}) {
  if (links.length === 0) return null;

  return (
    <div className="mt-2 space-y-1.5">
      {links.map((link) => {
        const key = link.evidence_id;
        if (link.evidence_type === "chunk") return <ChunkEvidenceRow key={key} link={link} />;
        if (link.evidence_type === "relation") return <RelationEvidenceRow key={key} link={link} />;
        if (link.evidence_type === "missing") return <MissingEvidenceRow key={key} link={link} />;
        return null;
      })}
    </div>
  );
}

// ── Claim card ────────────────────────────────────────────────────────────────

function ClaimCard({
  claim,
  evidenceLinks,
}: {
  claim: Claim;
  evidenceLinks: EvidenceLink[];
}) {
  const { t } = useTranslation();
  const linksForClaim = evidenceLinks.filter((l) => l.claim_id === claim.claim_id);

  return (
    <div className="panel border-l-4 border-l-demo-accent-green/50" data-tour={claim.claim_id}>
      <div className="flex items-start justify-between gap-3 mb-2">
        <p className="text-demo-base text-demo-text font-medium leading-snug">
          {claim.claim_text}
        </p>
        <span
          className={`badge ${SUPPORT_BADGE[claim.support_strength]} shrink-0`}
          title={t(`support.${claim.support_strength}_tooltip`)}
        >
          {t(`support.${claim.support_strength}`)}
        </span>
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs text-demo-text-muted font-mono">{claim.claim_id}</span>
        {claim.evidence_ids.length > 0 && (
          <div className="flex gap-1 flex-wrap">
            {claim.evidence_ids.map((eid) => (
              <span key={eid} className="badge badge-green text-xs">
                {eid}
              </span>
            ))}
          </div>
        )}
      </div>

      <EvidenceLinksForClaim claim={claim} links={linksForClaim} />
    </div>
  );
}

// ── Main view ─────────────────────────────────────────────────────────────────

export default function EvidenceView() {
  const { t } = useTranslation();
  const { result, isLoading } = useQueryStore();

  if (isLoading) return <EvidenceSkeleton />;

  if (result && result.claims.length > 0) {
    const strongCount = result.claims.filter(
      (c) => c.support_strength === "strong_support"
    ).length;
    const unsupportedCount = result.claims.filter(
      (c) => c.support_strength === "unsupported"
    ).length;

    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2" data-tour="evidence-header">
          <h2 className="text-demo-2xl font-bold text-demo-accent-green" title={t("evidence.titleTitle")}>{t("evidence.title")}</h2>
          <div className="flex items-center gap-2 flex-wrap">
            {strongCount > 0 && (
              <span className="badge badge-green" title={t("evidence.strongTitle")}>
                {strongCount} {t("evidence.strong")}
              </span>
            )}
            {unsupportedCount > 0 && (
              <span className="badge badge-red" title={t("evidence.unsupportedTitle")}>
                {unsupportedCount} {t("evidence.unsupported")}
              </span>
            )}
          </div>
        </div>

        <div className="space-y-3">
          {result.claims.map((claim) => (
            <ClaimCard
              key={claim.claim_id}
              claim={claim}
              evidenceLinks={result.evidence_links}
            />
          ))}
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title={t("evidence.title")}
      purpose={t("placeholderContent.evidence.purpose")}
      accentColor="text-demo-accent-green"
      willShow={[
        t("placeholderContent.evidence.item1"),
        t("placeholderContent.evidence.item2"),
        t("placeholderContent.evidence.item3"),
        t("placeholderContent.evidence.item4"),
        t("placeholderContent.evidence.item5"),
      ]}
    />
  );
}
