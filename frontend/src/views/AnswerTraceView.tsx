import { useTranslation } from "react-i18next";
import PlaceholderPanel from "../components/PlaceholderPanel";
import { AnswerTraceSkeleton } from "../components/Skeleton";
import type { SupportStrength, TraceSpan } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";

// ── Support strength ──────────────────────────────────────────────────────────

const SUPPORT_BADGE: Record<SupportStrength, string> = {
  strong_support: "badge-green",
  partial_support: "badge-amber",
  weak_support: "badge bg-demo-accent-amber/10 text-demo-accent-amber",
  unsupported: "badge-red",
};

// ── Span step color map ───────────────────────────────────────────────────────

const SPAN_BADGE: Record<string, string> = {
  vector_search: "badge bg-demo-accent-amber/20 text-demo-accent-amber",
  graph_expansion: "badge bg-demo-accent-cyan/20 text-demo-accent-cyan",
  reranking: "badge bg-demo-accent-green/20 text-demo-accent-green",
  semantic_interpretation: "badge bg-demo-accent-violet/20 text-demo-accent-violet",
  evidence_selection: "badge bg-demo-accent/20 text-demo-accent",
};

function spanBadgeClass(spanName: string): string {
  return SPAN_BADGE[spanName] ?? "badge bg-demo-muted/20 text-demo-text-muted";
}

const SPAN_DOT: Record<string, string> = {
  vector_search: "border-demo-accent-amber bg-demo-accent-amber/20",
  graph_expansion: "border-demo-accent-cyan bg-demo-accent-cyan/20",
  reranking: "border-demo-accent-green bg-demo-accent-green/20",
  semantic_interpretation: "border-demo-accent-violet bg-demo-accent-violet/30",
  evidence_selection: "border-demo-accent bg-demo-accent/20",
};

function spanDotClass(spanName: string): string {
  return SPAN_DOT[spanName] ?? "border-demo-border bg-demo-bg";
}

// ── Format helpers ────────────────────────────────────────────────────────────

function formatDuration(ms: number): string {
  if (ms < 1) return `${(ms).toFixed(2)} ms`;
  if (ms < 1000) return `${ms.toFixed(1)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}

function formatValue(v: unknown): string {
  if (v === null || v === undefined) return "—";
  if (Array.isArray(v)) {
    if (v.length === 0) return "[]";
    if (v.length <= 4) return v.join(", ");
    return `${v.slice(0, 3).join(", ")} +${v.length - 3} more`;
  }
  return String(v);
}

// ── Metadata grid (inputs / outputs) ─────────────────────────────────────────

function MetaGrid({ data, label }: { data: Record<string, unknown>; label: string }) {
  const entries = Object.entries(data).filter(([, v]) => v !== null && v !== undefined);
  if (entries.length === 0) return null;

  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-demo-text-muted font-medium mb-1">
        {label}
      </p>
      <div className="grid grid-cols-2 gap-x-4 gap-y-0.5">
        {entries.map(([k, v]) => (
          <div key={k} className="flex items-baseline gap-1 min-w-0">
            <span className="text-[10px] text-demo-text-muted shrink-0">{k}:</span>
            <span
              className="text-[10px] font-mono text-demo-text truncate"
              title={formatValue(v)}
            >
              {formatValue(v)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Single span row ───────────────────────────────────────────────────────────

function SpanRow({ span, isLast }: { span: TraceSpan; isLast: boolean }) {
  const { t } = useTranslation();
  const title = t(`answer.span_${span.span_name}`);
  return (
    <div className="flex gap-3">
      {/* Timeline dot + connector */}
      <div className="flex flex-col items-center shrink-0">
        <div
          className={[
            "w-3 h-3 rounded-full border-2 mt-0.5",
            spanDotClass(span.span_name),
          ].join(" ")}
        />
        {!isLast && <div className="w-px flex-1 bg-demo-border mt-1" />}
      </div>

      {/* Content */}
      <div className="pb-4 flex-1 min-w-0 space-y-2">
        {/* Header row */}
        <div className="flex items-center gap-2 flex-wrap">
          <span
            className={spanBadgeClass(span.span_name)}
            title={title}
          >
            {span.span_name.replace(/_/g, " ")}
          </span>
          <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs font-mono">
            {formatDuration(span.duration_ms)}
          </span>
          {span.notes && (
            <span className="text-xs text-demo-text-muted italic truncate">{span.notes}</span>
          )}
        </div>

        {/* Inputs / Outputs */}
        <div className="grid grid-cols-2 gap-3">
          <MetaGrid data={span.inputs} label="inputs" />
          <MetaGrid data={span.outputs} label="outputs" />
        </div>
      </div>
    </div>
  );
}

// ── Main view ─────────────────────────────────────────────────────────────────

export default function AnswerTraceView() {
  const { t } = useTranslation();
  const { result, isLoading } = useQueryStore();

  if (isLoading) return <AnswerTraceSkeleton />;

  if (result) {
    const totalMs = result.trace_spans.reduce((acc, s) => acc + s.duration_ms, 0);

    return (
      <div className="space-y-4" data-tour="answer-section">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-demo-2xl font-bold text-demo-text" title={t("answer.titleTitle")}>{t("answer.title")}</h2>
          <div className="flex gap-2 flex-wrap">
            <span className="badge bg-demo-muted/30 text-demo-text-muted font-mono text-xs" title={t("answer.traceIdTitle")}>
              {result.trace_id}
            </span>
          </div>
        </div>

        {/* Answer text */}
        <div className="panel border-l-4 border-l-demo-accent/60" title={t("answer.answerTitle")}>
          <p className="text-demo-sm text-demo-text-muted mb-2 uppercase tracking-wider font-medium">
            {t("answer.answer")}
          </p>
          <p className="text-demo-lg text-demo-text leading-relaxed">{result.answer_text}</p>
        </div>

        {/* Claims */}
        {result.claims.length > 0 && (
          <div className="panel" title={t("answer.claimsTitle")}>
            <p className="panel-title">{t("answer.claims")} ({result.claims.length})</p>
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

        {/* Execution trace */}
        <div className="panel" title={t("answer.executionTraceTitle")}>
          <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
            <p className="panel-title mb-0">
              {t("answer.executionTrace")} ({result.trace_spans.length} spans)
            </p>
            {totalMs > 0 && (
              <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs font-mono">
                {t("answer.total")} {formatDuration(totalMs)}
              </span>
            )}
          </div>

          {result.trace_spans.length === 0 ? (
            <p className="text-demo-sm text-demo-text-muted">{t("answer.noTrace")}</p>
          ) : (
            <div>
              {result.trace_spans.map((span, i) => (
                <SpanRow
                  key={span.span_id + i}
                  span={span}
                  isLast={i === result.trace_spans.length - 1}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <PlaceholderPanel
      title={t("answer.title")}
      purpose={t("placeholderContent.answer.purpose")}
      accentColor="text-demo-text"
      willShow={[
        t("placeholderContent.answer.item1"),
        t("placeholderContent.answer.item2"),
        t("placeholderContent.answer.item3"),
        t("placeholderContent.answer.item4"),
        t("placeholderContent.answer.item5"),
      ]}
    />
  );
}
