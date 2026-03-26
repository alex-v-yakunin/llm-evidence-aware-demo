import { useTranslation } from "react-i18next";
import PlaceholderPanel from "../components/PlaceholderPanel";
import { SemanticSkeleton } from "../components/Skeleton";
import type { CanonicalConcept } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

const CONCEPT_TYPE_BADGE: Record<string, string> = {
  component: "badge bg-demo-accent/20 text-demo-accent",
  process:   "badge bg-demo-accent-cyan/20 text-demo-accent-cyan",
  risk:      "badge bg-demo-accent-red/20 text-demo-accent-red",
  metric:    "badge bg-demo-accent-amber/20 text-demo-accent-amber",
  policy:    "badge bg-demo-accent-violet/20 text-demo-accent-violet",
};

function conceptTypeBadge(t: string): string {
  return CONCEPT_TYPE_BADGE[t] ?? "badge bg-demo-muted/20 text-demo-text-muted";
}

function ConceptCard({ concept }: { concept: CanonicalConcept }) {
  return (
    <div className="rounded-lg border border-demo-accent/20 bg-demo-bg/50 p-3 space-y-2">
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-mono text-demo-sm font-semibold text-demo-accent">
          {concept.concept_id}
        </span>
        <span className={conceptTypeBadge(concept.concept_type)}>
          {concept.concept_type}
        </span>
      </div>
      <p className="text-xs text-demo-text-muted leading-relaxed">{concept.description}</p>
      {concept.aliases.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {concept.aliases.map((a) => (
            <span
              key={a}
              className="text-[10px] font-mono text-demo-accent-amber/80 bg-demo-accent-amber/10 border border-demo-accent-amber/20 rounded px-1"
            >
              {a}
            </span>
          ))}
        </div>
      )}
      {concept.excluded_doc_ids.length > 0 && (
        <div className="flex flex-wrap gap-1 items-center">
          <span className="text-[10px] text-demo-accent-red/70 uppercase tracking-wider">
            excludes:
          </span>
          {concept.excluded_doc_ids.map((id) => (
            <span
              key={id}
              className="text-[10px] font-mono text-demo-accent-red/70 bg-demo-accent-red/10 border border-demo-accent-red/20 rounded px-1"
            >
              {id}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function SemanticInterpretationView() {
  const { t } = useTranslation();
  const { result, isLoading } = useQueryStore();
  const si = result?.semantic_interpretation;

  if (isLoading) return <SemanticSkeleton />;

  if (si) {
    return (
      <div className="space-y-4" data-tour="semantic-section">
        <div className="flex items-center justify-between">
          <h2 className="text-demo-2xl font-bold text-demo-accent">{t("semantic.title")}</h2>
        </div>

        {/* Raw query */}
        <div className="panel" title={t("semantic.rawQueryTitle")}>
          <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
            {t("semantic.rawQuery")}
          </p>
          <p className="text-demo-base font-mono text-demo-text">{si.raw_query}</p>
        </div>

        {/* Canonical concepts */}
        {si.canonical_concepts.length > 0 && (
          <div className="panel" title={t("semantic.canonicalConceptsTitle")}>
            <p className="panel-title text-demo-accent">
              {t("semantic.canonicalConcepts")} ({si.canonical_concepts.length})
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
              {si.canonical_concepts.map((c) => (
                <ConceptCard key={c.concept_id} concept={c} />
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Resolved aliases */}
          <div className="panel" title={t("semantic.resolvedAliasesTitle")}>
            <p className="panel-title text-demo-accent-amber">{t("semantic.resolvedAliases")}</p>
            {Object.entries(si.resolved_aliases).length === 0 ? (
              <p className="text-demo-sm text-demo-text-muted">{t("semantic.none")}</p>
            ) : (
              <dl className="space-y-1">
                {Object.entries(si.resolved_aliases).map(([alias, canonical]) => (
                  <div key={alias} className="flex items-center gap-2 text-demo-sm">
                    <span className="font-mono text-demo-accent-amber">{alias}</span>
                    <span className="text-demo-text-muted">→</span>
                    <span className="font-mono text-demo-accent">{canonical}</span>
                  </div>
                ))}
              </dl>
            )}
          </div>

          {/* Semantic warnings */}
          <div className="panel" title={t("semantic.semanticWarningsTitle")}>
            <p className="panel-title text-demo-accent-amber">{t("semantic.semanticWarnings")}</p>
            {si.semantic_warnings.length === 0 ? (
              <p className="text-demo-sm text-demo-accent-green">{t("semantic.noWarnings")}</p>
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

        {/* Interpretation notes */}
        {si.interpretation_notes && (
          <div className="panel bg-demo-accent/5 border-demo-accent/20">
            <p className="text-demo-sm text-demo-text-muted mb-1 uppercase tracking-wider font-medium">
              {t("semantic.notes")}
            </p>
            <p className="text-demo-sm text-demo-text leading-relaxed">
              {si.interpretation_notes}
            </p>
          </div>
        )}
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title={t("semantic.title")}
      purpose={t("placeholderContent.semantic.purpose")}
      accentColor="text-demo-accent"
      willShow={[
        t("placeholderContent.semantic.item1"),
        t("placeholderContent.semantic.item2"),
        t("placeholderContent.semantic.item3"),
        t("placeholderContent.semantic.item4"),
        t("placeholderContent.semantic.item5"),
        t("placeholderContent.semantic.item6"),
      ]}
    />
  );
}
