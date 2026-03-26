import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import type { CorpusDocument } from "../lib/api";
import { getCorpusDocuments } from "../lib/api";

// ── Type badge colors ─────────────────────────────────────────────────────────

const TYPE_BADGE: Record<CorpusDocument["doc_type"], string> = {
  adr: "badge-accent",
  system: "badge-cyan",
  incident: "badge-red",
  policy: "badge-amber",
  committee: "badge-violet",
};

const TYPE_LABEL: Record<CorpusDocument["doc_type"], string> = {
  adr: "ADR",
  system: "SYS",
  incident: "INC",
  policy: "POL",
  committee: "COM",
};

const ALL_TYPES = ["adr", "system", "incident", "policy", "committee"] as const;

// ── i18n helpers ──────────────────────────────────────────────────────────────

const STATUS_I18N: Record<string, string> = {
  accepted:   "corpus.docStatusAccepted",
  superseded: "corpus.docStatusSuperseded",
  open:       "corpus.docStatusOpen",
  closed:     "corpus.docStatusClosed",
  deprecated: "corpus.docStatusDeprecated",
};

const DOMAIN_I18N: Record<string, string> = {
  auth:          "corpus.domainAuth",
  api:           "corpus.domainApi",
  cdn:           "corpus.domainCdn",
  notifications: "corpus.domainNotifications",
  payments:      "corpus.domainPayments",
  streaming:     "corpus.domainStreaming",
  users:         "corpus.domainUsers",
};

function useTranslatedDomain(domain: string | undefined, t: (k: string) => string): string | undefined {
  if (!domain) return undefined;
  return domain
    .split(/[,\s]+/)
    .filter(Boolean)
    .map((seg) => (DOMAIN_I18N[seg.trim()] ? t(DOMAIN_I18N[seg.trim()]) : seg.trim()))
    .join(", ");
}

// ── Document card ─────────────────────────────────────────────────────────────

function DocCard({ doc }: { doc: CorpusDocument }) {
  const { t } = useTranslation();
  const badgeClass = TYPE_BADGE[doc.doc_type];
  const translatedDomain = useTranslatedDomain(doc.domain, t);
  const translatedStatus = doc.status
    ? (STATUS_I18N[doc.status] ? t(STATUS_I18N[doc.status]) : doc.status)
    : undefined;

  return (
    <div className="panel flex flex-col gap-2">
      {/* Header row */}
      <div className="flex items-start gap-2">
        <span className={`badge ${badgeClass} shrink-0 text-xs font-mono`}>
          {TYPE_LABEL[doc.doc_type]}
        </span>
        <span className="font-mono text-xs text-demo-text-muted shrink-0 pt-px">
          {doc.doc_id}
        </span>
      </div>

      {/* Title */}
      <p className="text-demo-sm font-semibold text-demo-text leading-snug line-clamp-2">
        {doc.title}
      </p>

      {/* Summary */}
      <p className="text-xs text-demo-text-muted leading-relaxed line-clamp-3 flex-1">
        {doc.summary}
      </p>

      {/* Metadata chips */}
      <div className="flex flex-wrap gap-1.5 mt-auto pt-1">
        {doc.date && (
          <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs">
            {doc.date}
          </span>
        )}
        {translatedStatus && (
          <span
            className={`badge text-xs ${
              doc.status === "accepted"
                ? "badge-green"
                : doc.status === "superseded"
                  ? "badge-amber"
                  : "badge-red"
            }`}
          >
            {translatedStatus}
          </span>
        )}
        {translatedDomain && (
          <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs">
            {translatedDomain}
          </span>
        )}
        {doc.owner && (
          <span className="badge bg-demo-muted/20 text-demo-text-muted text-xs">
            {doc.owner}
          </span>
        )}
        {doc.affected_systems && doc.affected_systems.length > 0 && (
          <span className="badge badge-cyan text-xs" title={doc.affected_systems.join(", ")}>
            {t("corpus.docAffectedSystems", { count: doc.affected_systems.length })}
          </span>
        )}
        {doc.related && doc.related.length > 0 && (
          <span
            className="badge bg-demo-muted/20 text-demo-text-muted text-xs"
            title={doc.related.join(", ")}
          >
            {t("corpus.docRelatedDocs", { count: doc.related.length })}
          </span>
        )}
      </div>
    </div>
  );
}

// ── Skeleton ──────────────────────────────────────────────────────────────────

function DocCardSkeleton() {
  return (
    <div className="panel flex flex-col gap-2 animate-pulse">
      <div className="flex items-start gap-2">
        <div className="h-5 w-10 rounded bg-demo-muted/30" />
        <div className="h-5 w-16 rounded bg-demo-muted/20" />
      </div>
      <div className="h-4 w-3/4 rounded bg-demo-muted/30" />
      <div className="space-y-1.5">
        <div className="h-3 w-full rounded bg-demo-muted/20" />
        <div className="h-3 w-5/6 rounded bg-demo-muted/20" />
        <div className="h-3 w-4/6 rounded bg-demo-muted/20" />
      </div>
    </div>
  );
}

// ── Main panel ────────────────────────────────────────────────────────────────

type FilterType = CorpusDocument["doc_type"] | "all";

export default function CorpusDocumentsPanel() {
  const { t } = useTranslation();
  const [docs, setDocs] = useState<CorpusDocument[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterType>("all");
  const [search, setSearch] = useState("");

  useEffect(() => {
    setIsLoading(true);
    setError(null);
    getCorpusDocuments()
      .then((data) => {
        setDocs(data);
        setIsLoading(false);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : String(err));
        setIsLoading(false);
      });
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return docs.filter((d) => {
      if (filter !== "all" && d.doc_type !== filter) return false;
      if (!q) return true;
      return (
        d.doc_id.toLowerCase().includes(q) ||
        d.title.toLowerCase().includes(q) ||
        d.summary.toLowerCase().includes(q)
      );
    });
  }, [docs, filter, search]);

  const FILTER_PILLS: { value: FilterType; label: string }[] = [
    { value: "all", label: t("corpus.filterAll") },
    { value: "adr", label: "ADR" },
    { value: "system", label: "SYS" },
    { value: "incident", label: "INC" },
    { value: "policy", label: "POL" },
    { value: "committee", label: "COM" },
  ];

  return (
    <div className="flex flex-col h-full min-h-0 gap-3">
      {/* Controls */}
      <div className="flex flex-wrap items-center gap-2 shrink-0">
        {/* Type filter pills */}
        <div className="flex flex-wrap gap-1.5">
          {FILTER_PILLS.map((pill) => (
            <button
              key={pill.value}
              onClick={() => setFilter(pill.value)}
              className={[
                "px-3 py-1 rounded-full border text-xs font-medium transition-colors",
                filter === pill.value
                  ? "bg-demo-accent/20 text-demo-accent border-demo-accent"
                  : "text-demo-text-muted border-demo-border hover:border-demo-muted",
              ].join(" ")}
            >
              {pill.label}
              {pill.value !== "all" && (
                <span className="ml-1 opacity-60">
                  {docs.filter((d) => d.doc_type === pill.value).length}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Search */}
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t("corpus.searchPlaceholder")}
          className="ml-auto px-3 py-1 rounded border border-demo-border bg-demo-bg text-demo-sm text-demo-text placeholder:text-demo-text-muted focus:outline-none focus:border-demo-accent w-48"
        />

        {/* Result count */}
        {!isLoading && (
          <span className="text-xs text-demo-text-muted whitespace-nowrap">
            {filtered.length} / {docs.length}
          </span>
        )}
      </div>

      {/* Grid */}
      <div className="flex-1 min-h-0 overflow-y-auto">
        {error ? (
          <p className="text-demo-sm text-demo-accent-red p-4">{error}</p>
        ) : isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
            {Array.from({ length: 9 }).map((_, i) => (
              <DocCardSkeleton key={i} />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <p className="text-demo-sm text-demo-text-muted p-4">{t("corpus.noDocuments")}</p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3 pb-4">
            {filtered.map((doc) => (
              <DocCard key={doc.doc_id} doc={doc} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
