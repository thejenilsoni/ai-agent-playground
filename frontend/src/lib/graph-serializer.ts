/** Graph serializer - converts React Flow format to/from backend JSON */

import type { Node, Edge } from "@xyflow/react";
import type { GraphConfig, NodeType } from "@/types/agent";

/**
 * Serialize React Flow nodes and edges to the backend format.
 * Strips UI-only properties (selected, dragging, etc.)
 */
export function serializeGraph(nodes: Node[], edges: Edge[]): GraphConfig {
  return {
    nodes: nodes.map((node) => ({
      id: node.id,
      type: (node.type || "default") as NodeType,
      position: { x: node.position.x, y: node.position.y },
      data: node.data as Record<string, unknown>,
    })),
    edges: edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      sourceHandle: edge.sourceHandle || null,
      targetHandle: edge.targetHandle || null,
    })),
  };
}

/**
 * Deserialize backend JSON to React Flow format.
 */
export function deserializeGraph(graph: GraphConfig): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = graph.nodes.map((node) => ({
    id: node.id,
    type: node.type,
    position: node.position,
    data: node.data,
  }));

  const edges: Edge[] = graph.edges.map((edge) => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    sourceHandle: edge.sourceHandle,
    targetHandle: edge.targetHandle,
    type: "smoothstep",
    animated: true,
  }));

  return { nodes, edges };
}
