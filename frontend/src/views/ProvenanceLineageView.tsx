import { useTranslation } from "react-i18next";
import PlaceholderPanel from "../components/PlaceholderPanel";
import { ProvenanceSkeleton } from "../components/Skeleton";
import type { LineageEvent, ProvenanceRecord } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

// ── Stage color map ───────────────────────────────────────────────────────────

const STAGE_BADGE: Record<string, string> = {
  // Ingestion family
  raw_ingestion: "badge bg-demo-accent-cyan/20 text-demo-accent-cyan",
  chunking: "badge bg-demo-accent-cyan/15 text-demo-accent-cyan",
  entity_extraction: "badge bg-demo-accent-cyan/10 text-demo-accent-cyan",
  relation_construction: "badge bg-demo-accent-cyan/10 text-demo-accent-cyan",
  // Indexing family
  vector_indexing: "badge bg-demo-accent-amber/20 text-demo-accent-amber",
  graph_loading: "badge bg-demo-accent-amber/15 text-demo-accent-amber",
  // Retrieval + evidence family
  retrieval_execution: "badge bg-demo-accent-green/20 text-demo-accent-green",
  evidence_selection: "badge bg-demo-accent/20 text-demo-accent",
  // Semantic family (SC-L3 highlight)
  semantic_interpretation: "badge bg-demo-accent-violet/25 text-demo-accent-violet",
};

function stageBadgeClass(stageName: string): string {
  return STAGE_BADGE[stageName] ?? "badge bg-demo-muted/20 text-demo-text-muted";
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function intersect(a: string[], b: string[]): string[] {
  const setB = new Set(b);
  return a.filter((id) => setB.has(id));
}

// ── Provenance card ───────────────────────────────────────────────────────────

function ProvenanceCard({ record }: { record: ProvenanceRecord }) {
  const { t } = useTranslation();
  const hasTrustNote = record.trust_note != null && record.trust_note !== "";

  return (
    <div
      className={[
        "rounded-lg border p-3 space-y-2",
        hasTrustNote
          ? "border-demo-accent-amber/40 bg-demo-accent-amber/5"
          : "border-demo-border bg-demo-bg/50",
      ].join(" ")}
    >
      {/* Header row */}
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-mono text-xs text-demo-text">{record.object_id}</span>
        <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs">
          {record.object_type}
        </span>
      </div>

      {/* Agents */}
      <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
        <div>
          <dt className="text-demo-text-muted uppercase tracking-wider text-[10px]">
            Produced by
          </dt>
          <dd className="text-demo-text">
            {record.producing_agent.name ?? record.producing_agent.agent_id ?? "—"}
          </dd>
        </div>
        <div>
          <dt className="text-demo-text-muted uppercase tracking-wider text-[10px]">
            Approved by
          </dt>
          <dd className="text-demo-text">
            {record.approving_agent?.name ?? record.approving_agent?.agent_id ?? "—"}
          </dd>
        </div>
      </dl>

      {/* Timestamp */}
      {record.created_at && (
        <p className="text-[10px] text-demo-text-muted font-mono">{record.created_at}</p>
      )}

      {/* Trust note (SC-P3/P4) — amber highlighted when present */}
      {hasTrustNote && (
        <div className="flex gap-2 rounded bg-demo-accent-amber/10 border border-demo-accent-amber/30 p-2" title={t("provenance.trustNoteBlockTitle")}>
          <span className="text-demo-accent-amber text-sm shrink-0">⚠</span>
          <p className="text-xs text-demo-accent-amber leading-relaxed">
            {record.trust_note}
          </p>
        </div>
      )}
    </div>
  );
}

// ── Lineage event row ─────────────────────────────────────────────────────────

function LineageEventRow({
  event,
  nextEvent,
  isLast,
}: {
  event: LineageEvent;
  nextEvent?: LineageEvent;
  isLast: boolean;
}) {
  const isSemantic = event.stage_name === "semantic_interpretation";

  // Edge IDs = IDs in this event's input_object_ids that were produced by the
  // next event's output_object_ids — visualises the flow "next produced → this consumed"
  const edgeIds = nextEvent
    ? intersect(event.input_object_ids, nextEvent.output_object_ids)
    : [];

  return (
    <div className="flex gap-3">
      {/* Connector column */}
      <div className="flex flex-col items-center">
        <div
          className={[
            "w-3 h-3 rounded-full border-2 shrink-0 mt-0.5",
            isSemantic
              ? "border-demo-accent-violet bg-demo-accent-violet/30"
              : "border-demo-border bg-demo-bg",
          ].join(" ")}
        />
        {!isLast && (
          <div className="flex flex-col items-center w-full flex-1 mt-1">
            {/* Top segment of connector line */}
            <div className="w-px flex-1 bg-demo-border" />
            {/* Edge-ID pills — show which object IDs flowed between this stage
                and the next (earlier) stage in the upstream chain */}
            {edgeIds.length > 0 && (
              <div
                className="flex flex-col gap-0.5 py-1 items-center"
                data-testid="edge-ids"
              >
                {edgeIds.slice(0, 3).map((id) => (
                  <span
                    key={id}
                    className="font-mono text-[9px] text-demo-accent-cyan/80 bg-demo-accent-cyan/10 border border-demo-accent-cyan/20 rounded px-1 whitespace-nowrap"
                  >
                    {id}
                  </span>
                ))}
                {edgeIds.length > 3 && (
                  <span className="text-[9px] text-demo-text-muted">
                    +{edgeIds.length - 3}
                  </span>
                )}
              </div>
            )}
            {/* Bottom segment of connector line */}
            <div className="w-px flex-1 bg-demo-border" />
          </div>
        )}
      </div>

      {/* Content */}
      <div
        className={[
          "pb-3 flex-1 min-w-0",
          isSemantic
            ? "rounded-lg border border-demo-accent-violet/30 bg-demo-accent-violet/5 p-2 -mt-0.5"
            : "",
        ].join(" ")}
      >
        {/* Stage badge + job ID */}
        <div className="flex items-center gap-2 flex-wrap mb-1">
          <span className={stageBadgeClass(event.stage_name)}>
            {event.stage_name.replace(/_/g, " ")}
          </span>
          {event.job_id && (
            <span className="text-[10px] font-mono text-demo-text-muted">
              {event.job_id}
            </span>
          )}
        </div>

        {/* Notes */}
        {event.notes && (
          <p className="text-xs text-demo-text leading-relaxed mb-1">{event.notes}</p>
        )}

        {/* Consumed (input) IDs */}
        {event.input_object_ids.length > 0 && (
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <span className="text-[9px] text-demo-text-muted uppercase tracking-wider mr-0.5">
              ← in
            </span>
            {event.input_object_ids.slice(0, 4).map((id) => (
              <span
                key={id}
                data-testid="input-id"
                className="text-[10px] font-mono text-demo-accent-cyan/70 bg-demo-accent-cyan/5 border border-demo-accent-cyan/15 rounded px-1"
              >
                {id}
              </span>
            ))}
            {event.input_object_ids.length > 4 && (
              <span className="text-[10px] text-demo-text-muted">
                +{event.input_object_ids.length - 4}
              </span>
            )}
          </div>
        )}

        {/* Produced (output) IDs */}
        {event.output_object_ids.length > 0 && (
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <span className="text-[9px] text-demo-text-muted uppercase tracking-wider mr-0.5">
              → out
            </span>
            {event.output_object_ids.slice(0, 4).map((id) => (
              <span
                key={id}
                data-testid="output-id"
                className="text-[10px] font-mono text-demo-accent-green/70 bg-demo-accent-green/5 border border-demo-accent-green/15 rounded px-1"
              >
                {id}
              </span>
            ))}
            {event.output_object_ids.length > 4 && (
              <span className="text-[10px] text-demo-text-muted">
                +{event.output_object_ids.length - 4}
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// ── Main view ─────────────────────────────────────────────────────────────────

export default function ProvenanceLineageView() {
  const { t } = useTranslation();
  const { result, isLoading } = useQueryStore();

  if (isLoading) return <ProvenanceSkeleton />;

  const hasData =
    result &&
    (result.provenance_links.length > 0 || result.lineage_links.length > 0);

  if (hasData) {
    const trustNoteCount = result.provenance_links.filter(
      (r) => r.trust_note != null && r.trust_note !== ""
    ).length;

    const stageNames = [...new Set(result.lineage_links.map((e) => e.stage_name))];

    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-demo-2xl font-bold text-demo-accent-violet" title={t("provenance.titleTitle")}>
            {t("provenance.title")}
          </h2>
          <div className="flex items-center gap-2 flex-wrap">
            {trustNoteCount > 0 && (
              <span className="badge badge-amber" title={t("provenance.trustNotesTitle")}>
                {trustNoteCount} {trustNoteCount === 1 ? t("provenance.trustNote") : t("provenance.trustNotes")}
              </span>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Provenance column */}
          <div className="panel" title={t("provenance.provenanceTitle")}>
            <p className="panel-title text-demo-accent-violet">
              {t("provenance.provenance")} ({result.provenance_links.length})
            </p>

            {result.provenance_links.length === 0 ? (
              <p className="text-demo-sm text-demo-text-muted">
                {t("provenance.noProvenance")}
              </p>
            ) : (
              <div className="space-y-3">
                {result.provenance_links.map((rec) => (
                  <ProvenanceCard key={rec.record_id} record={rec} />
                ))}
              </div>
            )}
          </div>

          {/* Lineage column */}
          <div className="panel" title={t("provenance.lineageTitle")}>
            <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
              <p className="panel-title text-demo-accent-violet mb-0">
                {t("provenance.lineage")} ({result.lineage_links.length} events)
              </p>
              {stageNames.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {stageNames.map((s) => (
                    <span key={s} className={`${stageBadgeClass(s)} text-[10px]`} title={`${s.replace(/_/g, " ")}`}>
                      {s.replace(/_/g, " ")}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {result.lineage_links.length === 0 ? (
              <p className="text-demo-sm text-demo-text-muted">
                {t("provenance.noLineage")}
              </p>
            ) : (
              <div>
                {result.lineage_links.map((ev, i) => (
                  <LineageEventRow
                    key={ev.event_id}
                    event={ev}
                    nextEvent={result.lineage_links[i + 1]}
                    isLast={i === result.lineage_links.length - 1}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <PlaceholderPanel
          title={t("provenance.provenance")}
          purpose={t("placeholderContent.provenance.purpose")}
          accentColor="text-demo-accent-violet"
          willShow={[
            t("placeholderContent.provenance.item1"),
            t("placeholderContent.provenance.item2"),
            t("placeholderContent.provenance.item3"),
            t("placeholderContent.provenance.item4"),
          ]}
        />

        <PlaceholderPanel
          title={t("provenance.lineage")}
          purpose={t("placeholderContent.lineage.purpose")}
          accentColor="text-demo-accent-violet"
          willShow={[
            t("placeholderContent.lineage.item1"),
            t("placeholderContent.lineage.item2"),
            t("placeholderContent.lineage.item3"),
          ]}
        />
      </div>
    </div>
  );
}
