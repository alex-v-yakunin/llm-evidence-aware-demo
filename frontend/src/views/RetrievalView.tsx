import { useTranslation } from "react-i18next";
import PlaceholderPanel from "../components/PlaceholderPanel";
import { RetrievalSkeleton } from "../components/Skeleton";
import type { ContextItem, ExcludedItem } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

// ── Doc type color palette ────────────────────────────────────────────────────

const DOC_TYPE_BADGE: Record<string, string> = {
  adr: "badge bg-demo-accent/20 text-demo-accent",
  incident: "badge bg-demo-accent-red/20 text-demo-accent-red",
  system: "badge bg-demo-accent-cyan/20 text-demo-accent-cyan",
  committee: "badge bg-demo-accent-amber/20 text-demo-accent-amber",
  policy: "badge bg-demo-accent-violet/20 text-demo-accent-violet",
  unknown: "badge bg-demo-muted/30 text-demo-text-muted",
};

function docTypeBadge(docType?: string): string {
  return DOC_TYPE_BADGE[docType ?? "unknown"] ?? DOC_TYPE_BADGE.unknown;
}

// ── Source badge ──────────────────────────────────────────────────────────────

const SOURCE_BADGE: Record<string, string> = {
  vector: "badge bg-demo-accent-amber/15 text-demo-accent-amber",
  graph_recovery: "badge bg-demo-accent-cyan/15 text-demo-accent-cyan",
};

// ── Helpers to normalise the two response shapes ──────────────────────────────

function itemLabel(item: ContextItem): string {
  return item.doc_id ?? item.chunk_id ?? "—";
}

function itemScore(item: ContextItem): number | undefined {
  return item.final_score ?? item.score;
}

function itemText(item: ContextItem): string {
  if (item.text) return item.text;
  if (item.chunks && item.chunks.length > 0) return item.chunks[0].text;
  return "";
}

// ── Single candidate card ─────────────────────────────────────────────────────

function CandidateCard({
  item,
  borderClass = "border-demo-border",
  tourId,
}: {
  item: ContextItem;
  borderClass?: string;
  tourId?: string;
}) {
  const { t } = useTranslation();
  const score = itemScore(item);
  const text = itemText(item);
  const label = itemLabel(item);

  return (
    <div
      className={`bg-demo-bg/50 rounded p-3 border ${borderClass} space-y-1.5`}
      data-tour={tourId}
    >
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs font-mono text-demo-text-muted shrink-0">
          {label}
        </span>
        {item.doc_type && (
          <span className={docTypeBadge(item.doc_type)} title={t("retrieval.docTypeTitle")}>
            {item.doc_type}
          </span>
        )}
        {item.source && SOURCE_BADGE[item.source] && (
          <span className={SOURCE_BADGE[item.source]} title={item.source === "vector" ? t("retrieval.sourceVectorTitle") : t("retrieval.sourceGraphTitle")}>
            {item.source}
          </span>
        )}
        {item.hop_distance != null && (
          <span className="badge bg-demo-accent-cyan/10 text-demo-accent-cyan" title={t("retrieval.hopTitle")}>
            hop {item.hop_distance}
          </span>
        )}
        {item.rank != null && (
          <span className="badge bg-demo-muted/20 text-demo-text-muted" title={t("retrieval.rankTitle")}>
            #{item.rank}
          </span>
        )}
        {score != null && (
          <span className="badge badge-amber ml-auto shrink-0" title={t("retrieval.scoreTitle")}>
            {score.toFixed(3)}
          </span>
        )}
      </div>
      {text && (
        <p className="text-demo-sm text-demo-text leading-relaxed line-clamp-3">
          {text}
        </p>
      )}
      {item.relations && item.relations.length > 0 && (
        <p className="text-xs text-demo-text-muted">
          {item.relations.length} relation{item.relations.length !== 1 ? "s" : ""}
        </p>
      )}
    </div>
  );
}

// ── Excluded item card ────────────────────────────────────────────────────────

function ExcludedCard({ item }: { item: ExcludedItem }) {
  const { t } = useTranslation();
  return (
    <div className="bg-demo-bg/50 rounded p-3 border border-demo-accent-red/30 space-y-1">
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs font-mono text-demo-text-muted shrink-0">
          {item.doc_id}
        </span>
        {item.doc_type && (
          <span className={docTypeBadge(item.doc_type)}>{item.doc_type}</span>
        )}
      </div>
      <p className="text-demo-sm text-demo-accent-red" title={item.reason === "semantic_exclusion" ? t("retrieval.reasonSemanticTitle") : t("retrieval.reasonLowRankTitle")}>
        {item.reason}
      </p>
    </div>
  );
}

// ── Main view ─────────────────────────────────────────────────────────────────

export default function RetrievalView() {
  const { t } = useTranslation();
  const { result, isLoading } = useQueryStore();

  if (isLoading) return <RetrievalSkeleton />;

  if (result) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-demo-2xl font-bold text-demo-accent-amber">
            {t("retrieval.title")}
          </h2>
          <div className="flex items-center gap-2">
            <span className="badge bg-demo-muted/30 text-demo-text-muted font-mono text-xs" title={t("retrieval.modeTitle")}>
              {t("common.mode")}: {result.mode.replace(/_/g, " ")}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Retrieved candidates */}
          <div className="panel" title={t("retrieval.retrievedCandidatesTitle")}>
            <p className="panel-title text-demo-accent-amber">
              {t("retrieval.retrievedCandidates")} ({result.retrieved_candidates.length})
            </p>
            <div className="space-y-2">
              {result.retrieved_candidates.length === 0 ? (
                <p className="text-demo-sm text-demo-text-muted">{t("retrieval.noCandidates")}</p>
              ) : (
                result.retrieved_candidates.map((c, i) => (
                  <CandidateCard key={`${itemLabel(c)}-${i}`} item={c} />
                ))
              )}
            </div>
          </div>

          {/* Selected context */}
          <div className="panel" data-tour="selected-context-panel" title={t("retrieval.selectedContextTitle")}>
            <p className="panel-title text-demo-accent-green">
              {t("retrieval.selectedContext")} ({result.selected_context.length})
            </p>
            <div className="space-y-2">
              {result.selected_context.length === 0 ? (
                <p className="text-demo-sm text-demo-text-muted">{t("retrieval.noContext")}</p>
              ) : (
                result.selected_context.map((c, i) => (
                  <CandidateCard
                    key={`${itemLabel(c)}-${i}`}
                    item={c}
                    borderClass="border-demo-accent-green/30"
                    tourId={`item-${itemLabel(c)}`}
                  />
                ))
              )}
            </div>
          </div>

          {/* Excluded / missed items */}
          <div className="panel" data-tour="excluded-panel" title={t("retrieval.excludedMissedTitle")}>
            <p className="panel-title text-demo-accent-red">
              {t("retrieval.excludedMissed")} ({result.excluded_relevant_items.length})
            </p>
            {result.excluded_relevant_items.length === 0 ? (
              <p className="text-demo-sm text-demo-text-muted">
                {t("retrieval.noExcluded")}
              </p>
            ) : (
              <div className="space-y-2">
                {result.excluded_relevant_items.map((item) => (
                  <ExcludedCard key={item.doc_id} item={item} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title={t("retrieval.title")}
      purpose={t("placeholderContent.retrieval.purpose")}
      accentColor="text-demo-accent-amber"
      willShow={[
        t("placeholderContent.retrieval.item1"),
        t("placeholderContent.retrieval.item2"),
        t("placeholderContent.retrieval.item3"),
        t("placeholderContent.retrieval.item4"),
        t("placeholderContent.retrieval.item5"),
        t("placeholderContent.retrieval.item6"),
      ]}
    />
  );
}
