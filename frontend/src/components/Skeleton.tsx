// ── Primitive ─────────────────────────────────────────────────────────────────

function Sk({ className }: { className: string }) {
  return <div className={`skeleton ${className}`} />;
}

// ── Shared sub-shapes ─────────────────────────────────────────────────────────

/** A panel-shaped container that matches the .panel class visuals. */
function SkPanel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`bg-demo-surface border border-demo-border rounded-lg p-4 space-y-3 ${className}`}>
      {children}
    </div>
  );
}

/** A row with a short "title" block + optional small badge block. */
function SkPanelHeader({ badgeCount = 0 }: { badgeCount?: number }) {
  return (
    <div className="flex items-center gap-2 mb-1">
      <Sk className="h-4 w-32" />
      {Array.from({ length: badgeCount }).map((_, i) => (
        <Sk key={i} className="h-4 w-12 rounded-full" />
      ))}
    </div>
  );
}

/** A "card" block — matches the bg-demo-bg/50 rounded p-3 border pattern. */
function SkCard({ lines = 3 }: { lines?: number }) {
  const widths = ["w-full", "w-5/6", "w-4/6", "w-3/4", "w-2/3"];
  return (
    <div className="rounded p-3 border border-demo-border space-y-2 bg-demo-bg/50">
      <div className="flex items-center gap-2">
        <Sk className="h-3 w-24" />
        <Sk className="h-4 w-12 rounded-full" />
        <Sk className="h-4 w-10 rounded-full ml-auto" />
      </div>
      {Array.from({ length: lines }).map((_, i) => (
        <Sk key={i} className={`h-3 ${widths[i % widths.length]}`} />
      ))}
    </div>
  );
}

// ── SemanticSkeleton ──────────────────────────────────────────────────────────

export function SemanticSkeleton() {
  return (
    <div className="space-y-4">
      {/* Page title */}
      <Sk className="h-7 w-64" />

      {/* Raw query panel */}
      <SkPanel>
        <Sk className="h-3 w-20" />
        <Sk className="h-4 w-3/4" />
      </SkPanel>

      {/* Canonical concepts panel */}
      <SkPanel>
        <SkPanelHeader />
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="rounded-lg border border-demo-border bg-demo-bg/50 p-3 space-y-2">
              <div className="flex items-center gap-2">
                <Sk className="h-4 w-24" />
                <Sk className="h-4 w-16 rounded-full" />
              </div>
              <Sk className="h-3 w-full" />
              <Sk className="h-3 w-5/6" />
              <div className="flex gap-1 flex-wrap">
                <Sk className="h-4 w-10 rounded" />
                <Sk className="h-4 w-14 rounded" />
                <Sk className="h-4 w-8 rounded" />
              </div>
            </div>
          ))}
        </div>
      </SkPanel>

      {/* Aliases + Warnings 2-col */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <SkPanel>
          <SkPanelHeader />
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="flex items-center gap-2">
                <Sk className="h-3 w-20" />
                <Sk className="h-3 w-4" />
                <Sk className="h-3 w-24" />
              </div>
            ))}
          </div>
        </SkPanel>
        <SkPanel>
          <SkPanelHeader />
          <div className="space-y-2">
            {[1, 2].map((i) => (
              <div key={i} className="flex gap-2">
                <Sk className="h-3 w-3 shrink-0 rounded-full" />
                <Sk className="h-3 w-full" />
              </div>
            ))}
          </div>
        </SkPanel>
      </div>

      {/* Notes panel */}
      <SkPanel>
        <Sk className="h-3 w-16" />
        <Sk className="h-3 w-full" />
        <Sk className="h-3 w-4/5" />
      </SkPanel>
    </div>
  );
}

// ── RetrievalSkeleton ─────────────────────────────────────────────────────────

export function RetrievalSkeleton() {
  return (
    <div className="space-y-4">
      {/* Page title + mode badge */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <Sk className="h-7 w-40" />
        <Sk className="h-5 w-28 rounded-full" />
      </div>

      {/* 3-column grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {[
          { accent: "text-demo-accent-amber" },
          { accent: "text-demo-accent-green" },
          { accent: "text-demo-accent-red" },
        ].map((_, colIdx) => (
          <SkPanel key={colIdx}>
            <SkPanelHeader />
            <div className="space-y-2">
              {[1, 2, 3, 4].map((i) => (
                <SkCard key={i} lines={2} />
              ))}
            </div>
          </SkPanel>
        ))}
      </div>
    </div>
  );
}

// ── EvidenceSkeleton ──────────────────────────────────────────────────────────

export function EvidenceSkeleton() {
  return (
    <div className="space-y-4">
      {/* Page title + count badges */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <Sk className="h-7 w-52" />
        <div className="flex gap-2">
          <Sk className="h-5 w-20 rounded-full" />
          <Sk className="h-5 w-24 rounded-full" />
        </div>
      </div>

      {/* Claim cards */}
      <div className="space-y-3">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="panel border-l-4 border-l-demo-border space-y-3">
            {/* Claim header */}
            <div className="flex items-start justify-between gap-3">
              <div className="flex-1 space-y-2">
                <Sk className="h-4 w-full" />
                <Sk className="h-4 w-3/4" />
              </div>
              <Sk className="h-5 w-20 rounded-full shrink-0" />
            </div>
            {/* Claim ID + evidence IDs */}
            <div className="flex items-center gap-2">
              <Sk className="h-3 w-16" />
              <Sk className="h-4 w-12 rounded-full" />
              <Sk className="h-4 w-12 rounded-full" />
            </div>
            {/* Evidence sub-rows */}
            <div className="space-y-1.5">
              <div className="rounded p-2.5 border border-demo-border space-y-1.5 bg-demo-bg">
                <div className="flex gap-2">
                  <Sk className="h-4 w-14 rounded-full" />
                  <Sk className="h-4 w-10 rounded-full" />
                  <Sk className="h-4 w-10 rounded-full ml-auto" />
                </div>
                <Sk className="h-3 w-full" />
                <Sk className="h-3 w-4/5" />
              </div>
              {i % 2 === 0 && (
                <div className="rounded p-2.5 border border-demo-border flex items-center gap-2 bg-demo-bg">
                  <Sk className="h-4 w-14 rounded-full" />
                  <Sk className="h-3 w-16" />
                  <Sk className="h-3 w-4" />
                  <Sk className="h-3 w-20" />
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── ProvenanceSkeleton ────────────────────────────────────────────────────────

function SkProvenanceCard() {
  return (
    <div className="rounded-lg border border-demo-border bg-demo-bg/50 p-3 space-y-2">
      <div className="flex items-center gap-2">
        <Sk className="h-3 w-28" />
        <Sk className="h-4 w-14 rounded-full" />
      </div>
      <div className="grid grid-cols-2 gap-x-4 gap-y-1">
        <div className="space-y-1">
          <Sk className="h-2 w-16" />
          <Sk className="h-3 w-20" />
        </div>
        <div className="space-y-1">
          <Sk className="h-2 w-16" />
          <Sk className="h-3 w-20" />
        </div>
      </div>
      <Sk className="h-2 w-32" />
    </div>
  );
}

function SkLineageStep({ isLast = false }: { isLast?: boolean }) {
  return (
    <div className="flex gap-3">
      <div className="flex flex-col items-center">
        <Sk className="w-3 h-3 rounded-full shrink-0 mt-0.5" />
        {!isLast && <div className="w-px flex-1 bg-demo-border mt-1 min-h-[2rem]" />}
      </div>
      <div className="pb-3 flex-1 space-y-1.5">
        <div className="flex items-center gap-2">
          <Sk className="h-4 w-28 rounded-full" />
          <Sk className="h-3 w-20" />
        </div>
        <Sk className="h-3 w-full" />
        <div className="flex gap-1">
          <Sk className="h-3 w-10 rounded" />
          <Sk className="h-3 w-14 rounded" />
          <Sk className="h-3 w-10 rounded" />
        </div>
      </div>
    </div>
  );
}

export function ProvenanceSkeleton() {
  return (
    <div className="space-y-4">
      {/* Page title */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <Sk className="h-7 w-56" />
        <Sk className="h-5 w-28 rounded-full" />
      </div>

      {/* 2-column grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Provenance column */}
        <SkPanel>
          <SkPanelHeader />
          <div className="space-y-3">
            <SkProvenanceCard />
            <SkProvenanceCard />
            <SkProvenanceCard />
          </div>
        </SkPanel>

        {/* Lineage column */}
        <SkPanel>
          <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
            <Sk className="h-4 w-32" />
            <div className="flex gap-1">
              <Sk className="h-4 w-16 rounded-full" />
              <Sk className="h-4 w-20 rounded-full" />
            </div>
          </div>
          <div>
            <SkLineageStep />
            <SkLineageStep />
            <SkLineageStep />
            <SkLineageStep isLast />
          </div>
        </SkPanel>
      </div>
    </div>
  );
}

// ── AnswerTraceSkeleton ───────────────────────────────────────────────────────

function SkSpanRow({ isLast = false }: { isLast?: boolean }) {
  return (
    <div className="flex gap-3">
      <div className="flex flex-col items-center shrink-0">
        <Sk className="w-3 h-3 rounded-full mt-0.5" />
        {!isLast && <div className="w-px flex-1 bg-demo-border mt-1 min-h-[3rem]" />}
      </div>
      <div className="pb-4 flex-1 space-y-2">
        <div className="flex items-center gap-2">
          <Sk className="h-4 w-32 rounded-full" />
          <Sk className="h-4 w-14 rounded-full" />
          <Sk className="h-3 w-24" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1">
            <Sk className="h-2 w-10" />
            <Sk className="h-3 w-full" />
            <Sk className="h-3 w-4/5" />
          </div>
          <div className="space-y-1">
            <Sk className="h-2 w-10" />
            <Sk className="h-3 w-full" />
            <Sk className="h-3 w-3/4" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function AnswerTraceSkeleton() {
  return (
    <div className="space-y-4">
      {/* Page title + trace ID */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <Sk className="h-7 w-48" />
        <Sk className="h-5 w-32 rounded-full" />
      </div>

      {/* Answer text block */}
      <div className="panel border-l-4 border-l-demo-border space-y-3">
        <Sk className="h-3 w-16" />
        <Sk className="h-4 w-full" />
        <Sk className="h-4 w-full" />
        <Sk className="h-4 w-3/4" />
      </div>

      {/* Claims panel */}
      <SkPanel>
        <SkPanelHeader />
        <div className="space-y-2">
          {[1, 2, 3].map((i) => (
            <div key={i} className="flex items-start gap-3 bg-demo-bg/50 rounded p-3 border border-demo-border">
              <Sk className="h-3 w-12 shrink-0 mt-0.5" />
              <div className="flex-1 space-y-1.5">
                <Sk className="h-3 w-full" />
                <Sk className="h-3 w-4/5" />
              </div>
              <Sk className="h-5 w-20 rounded-full shrink-0" />
            </div>
          ))}
        </div>
      </SkPanel>

      {/* Execution trace panel */}
      <SkPanel>
        <div className="flex items-center justify-between mb-1">
          <Sk className="h-4 w-40" />
          <Sk className="h-4 w-16 rounded-full" />
        </div>
        <div>
          <SkSpanRow />
          <SkSpanRow />
          <SkSpanRow />
          <SkSpanRow isLast />
        </div>
      </SkPanel>
    </div>
  );
}
