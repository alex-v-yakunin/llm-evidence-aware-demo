import PlaceholderPanel from "../components/PlaceholderPanel";
import { useQueryStore } from "../state/queryStore";

export default function ProvenanceLineageView() {
  const { result } = useQueryStore();

  const hasData =
    result &&
    (result.provenance_links.length > 0 || result.lineage_links.length > 0);

  if (hasData) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-demo-2xl font-bold text-demo-accent-violet">
            Provenance / Lineage
          </h2>
          <span className="badge badge-violet">Phase 0 stub</span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="panel">
            <p className="panel-title text-demo-accent-violet">
              Provenance ({result.provenance_links.length})
            </p>
            <p className="text-demo-sm text-demo-text-muted">
              Provenance records will be populated in Phase 4.
            </p>
          </div>

          <div className="panel">
            <p className="panel-title text-demo-accent-violet">
              Lineage ({result.lineage_links.length})
            </p>
            <p className="text-demo-sm text-demo-text-muted">
              Lineage events will be populated in Phase 5.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <PlaceholderPanel
          title="Provenance"
          phase="Phase 4"
          purpose="Shows where each evidence item came from: source document, extraction activity, producing agent, and run ID."
          accentColor="text-demo-accent-violet"
          willShow={[
            "Source document ID and location",
            "Extraction activity (chunking, entity extraction, etc.)",
            "Producing agent (pipeline step or human)",
            "Run ID and timestamp",
            "Confidence or trust note",
            "Provenance chain from evidence item back to raw source",
          ]}
        />

        <PlaceholderPanel
          title="Lineage"
          phase="Phase 5"
          purpose="Shows how source data moved through the pipeline to become answerable evidence: ingestion → chunking → indexing → retrieval → evidence → answer."
          accentColor="text-demo-accent-violet"
          willShow={[
            "Lineage events: ingestion, chunking, entity extraction, graph load, vector index",
            "Retrieval execution event with mode and parameters",
            "Evidence selection event",
            "Prompt assembly event",
            "Answer generation event",
            "Answer-to-source lineage path (upstream trace)",
            "Downstream lineage from any source object",
          ]}
        />
      </div>
    </div>
  );
}
