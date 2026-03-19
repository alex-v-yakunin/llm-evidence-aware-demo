/**
 * GraphMapPanel — Cytoscape.js knowledge graph visualization.
 *
 * Fetches GET /corpus/graph and GET /corpus/graph-layout in parallel on mount.
 * When precomputed layout positions are available the graph uses Cytoscape
 * `preset` layout so node positions are stable across reloads and browser
 * sessions.  Falls back to `cose` layout if graph-layout returns 503.
 *
 * Uses a plain useRef+useEffect approach (no React wrapper library) to
 * initialise and manage the Cytoscape instance.
 * Nodes are colored by source_color_group; edges show relation_type labels.
 * When `result` changes, selected_context doc_ids are highlighted with a gold
 * border and increased size.
 */

import cytoscape from "cytoscape";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { QueryResult } from "../state/queryStore";

// ── API response types ────────────────────────────────────────────────────────
interface GraphNode {
  id: string;
  label: string;
  source_color_group: string;
  demo_role: string;
}

interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relation_type: string;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

interface LayoutNode {
  node_id: string;
  x: number;
  y: number;
}

interface GraphLayoutData {
  nodes: LayoutNode[];
}

/** Map from node_id → {x, y} pixel positions from the precomputed layout. */
type PositionMap = Record<string, { x: number; y: number }>;

// ── Color map (mirrors EmbeddingMapPanel) ─────────────────────────────────────
const COLOR_MAP: Record<string, string> = {
  adr: "#6366f1",
  incident: "#ef4444",
  system: "#06b6d4",
  policy: "#a855f7",
  committee: "#f59e0b",
  unknown: "#6b7280",
};

function colorFor(group: string): string {
  return COLOR_MAP[group] ?? COLOR_MAP.unknown;
}

// ── Component ─────────────────────────────────────────────────────────────────
interface Props {
  result?: QueryResult | null;
}

export default function GraphMapPanel({ result }: Props) {
  const { t } = useTranslation();
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [positionMap, setPositionMap] = useState<PositionMap | null>(null);
  const [status, setStatus] = useState<"loading" | "ok" | "error">("loading");

  // Fetch graph topology and precomputed layout positions in parallel.
  // The layout fetch is best-effort: a 503 (not built yet) is treated as
  // "no positions available" and the graph falls back to cose layout.
  useEffect(() => {
    const graphPromise = fetch("/api/corpus/graph").then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json() as Promise<GraphData>;
    });

    const layoutPromise = fetch("/api/corpus/graph-layout").then((r) => {
      if (r.status === 503) return null; // not built yet — use cose fallback
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json() as Promise<GraphLayoutData>;
    });

    Promise.all([graphPromise, layoutPromise])
      .then(([data, layout]) => {
        setGraphData(data);
        if (layout?.nodes?.length) {
          const pm: PositionMap = {};
          for (const n of layout.nodes) {
            pm[n.node_id] = { x: n.x, y: n.y };
          }
          setPositionMap(pm);
        }
        setStatus("ok");
      })
      .catch(() => setStatus("error"));
  }, []);

  // Initialise Cytoscape when data arrives and container is ready.
  // Uses preset layout (stable positions) when graph-layout.json is available;
  // falls back to cose (dynamic) when not built or positions are missing.
  useEffect(() => {
    if (status !== "ok" || !graphData || !containerRef.current) return;

    const elements: cytoscape.ElementDefinition[] = [
      ...graphData.nodes.map((n) => {
        const pos = positionMap?.[n.id];
        return {
          group: "nodes" as const,
          data: {
            id: n.id,
            label: n.label.replace(/^[A-Z]+-\d+:\s*/, ""),
            full_label: n.label,
            source_color_group: n.source_color_group,
            demo_role: n.demo_role,
          },
          // When preset layout is used Cytoscape reads position from here
          ...(pos ? { position: pos } : {}),
        };
      }),
      ...graphData.edges.map((e) => ({
        group: "edges" as const,
        data: {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.relation_type.replace(/_/g, " "),
        },
      })),
    ];

    // Use preset layout when precomputed positions cover all nodes;
    // fall back to cose when positions are absent or incomplete.
    const allNodesHavePositions =
      positionMap !== null &&
      graphData.nodes.every((n) => positionMap[n.id] !== undefined);

    const layout: cytoscape.LayoutOptions = allNodesHavePositions
      ? ({ name: "preset" } as cytoscape.LayoutOptions)
      : ({
          name: "cose",
          animate: false,
          randomize: false,
          nodeRepulsion: () => 8000,
          idealEdgeLength: () => 80,
          gravity: 0.25,
          numIter: 1000,
        } as unknown as cytoscape.LayoutOptions);

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: "node",
          style: {
            "background-color": (ele: cytoscape.NodeSingular) =>
              colorFor(ele.data("source_color_group") as string),
            label: "data(label)",
            color: "#e2e8f0",
            "font-size": "9px",
            "text-valign": "center",
            "text-halign": "center",
            "text-wrap": "wrap",
            "text-max-width": "60px",
            width: 36,
            height: 36,
            "border-width": 1.5,
            "border-color": "#1e293b",
            "overlay-padding": "4px",
          },
        },
        {
          selector: "node.highlighted",
          style: {
            "border-width": 3,
            "border-color": "#fbbf24",
            width: 48,
            height: 48,
            "font-size": "10px",
            "z-index": 10,
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.2,
            "line-color": "#334155",
            "target-arrow-color": "#475569",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(label)",
            color: "#64748b",
            "font-size": "7px",
            "text-rotation": "autorotate",
            "text-margin-y": -6,
            opacity: 0.7,
          },
        },
        {
          selector: "edge.highlighted",
          style: {
            "line-color": "#fbbf24",
            "target-arrow-color": "#fbbf24",
            opacity: 1,
            width: 2,
          },
        },
      ],
      layout,
      userZoomingEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: false,
      minZoom: 0.2,
      maxZoom: 4,
    });

    // Tooltip on hover: show full label + demo_role (e.g. graph_noise for weak relevance)
    cy.on("mouseover", "node", (evt) => {
      const node = evt.target as cytoscape.NodeSingular;
      const role = node.data("demo_role") as string | undefined;
      const fullLabel = node.data("full_label") as string;
      const labelWithRole =
        role && role !== "neutral" ? `${fullLabel} [${role.replace(/_/g, " ")}]` : fullLabel;
      node.style("label", labelWithRole);
    });
    cy.on("mouseout", "node", (evt) => {
      const node = evt.target as cytoscape.NodeSingular;
      node.style("label", node.data("label") as string);
    });

    cyRef.current = cy;

    const container = containerRef.current;
    const resizeObserver =
      container &&
      new ResizeObserver(() => {
        cy.resize();
      });
    if (resizeObserver && container) resizeObserver.observe(container);

    return () => {
      resizeObserver?.disconnect();
      cy.destroy();
      cyRef.current = null;
    };
  }, [status, graphData, positionMap]);

  // Apply highlights when result changes or when graph is (re)initialised.
  // This ensures selected nodes are highlighted immediately after switching
  // from Embedding Map to Graph Map without requiring another Run.
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    cy.elements().removeClass("highlighted");

    if (!result) return;

    const selectedDocIds = new Set(
      result.selected_context
        .map((c) => c.doc_id)
        .filter((d): d is string => Boolean(d))
    );

    cy.nodes().forEach((node) => {
      if (selectedDocIds.has(node.id())) {
        node.addClass("highlighted");
        // Also highlight connected edges among selected nodes
        node.connectedEdges().forEach((edge) => {
          const src = edge.source().id();
          const tgt = edge.target().id();
          if (selectedDocIds.has(src) && selectedDocIds.has(tgt)) {
            edge.addClass("highlighted");
          }
        });
      }
    });
  }, [result, status, graphData]);

  if (status === "loading") {
    return (
      <div className="flex items-center justify-center h-96 text-demo-text-muted text-demo-sm">
        {t("graphMap.loading")}
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="flex items-center justify-center h-96 text-red-400 text-demo-sm">
        {t("graphMap.error")}
      </div>
    );
  }

  return (
    <div className="w-full h-full min-h-0 flex flex-col rounded-lg overflow-hidden border border-demo-border bg-demo-surface">
      {/* Legend */}
      <div className="flex flex-wrap gap-3 px-4 py-2 border-b border-demo-border text-demo-xs shrink-0">
        {(
          [
            ["adr", "ADR"],
            ["system", "System"],
            ["incident", "Incident"],
            ["policy", "Policy"],
            ["committee", "Committee"],
          ] as const
        ).map(([group, name]) => (
          <span key={group} className="flex items-center gap-1">
            <span
              className="inline-block w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: colorFor(group) }}
            />
            <span className="text-demo-text-muted">{name}</span>
          </span>
        ))}
        <span className="flex items-center gap-1 ml-2">
          <span className="inline-block w-2.5 h-2.5 rounded-full border-2 border-amber-400" />
          <span className="text-amber-400">Selected context</span>
        </span>
      </div>
      {/* Cytoscape container — fills remaining height to bottom of page */}
      <div ref={containerRef} className="flex-1 min-h-[400px] w-full" />
    </div>
  );
}
