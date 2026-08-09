import { describe, it, expect } from "vitest";
import type { Node, Edge } from "@xyflow/react";
import type { GraphConfig } from "@/types/agent";
import { serializeGraph, deserializeGraph } from "@/lib/graph-serializer";

function makeNode(overrides: Partial<Node> = {}): Node {
  return {
    id: "node-1",
    type: "llm_call",
    position: { x: 10, y: 20 },
    data: { label: "LLM Call", model: "gpt-4o" },
    selected: false,
    dragging: false,
    ...overrides,
  } as Node;
}

function makeEdge(overrides: Partial<Edge> = {}): Edge {
  return {
    id: "edge-1",
    source: "node-1",
    target: "node-2",
    sourceHandle: null,
    targetHandle: null,
    ...overrides,
  } as Edge;
}

describe("serializeGraph", () => {
  it("converts React Flow nodes/edges into the backend GraphConfig shape", () => {
    const nodes: Node[] = [
      makeNode({ id: "a", type: "prompt_template", position: { x: 1, y: 2 }, data: { foo: "bar" } }),
      makeNode({ id: "b", type: "llm_call", position: { x: 3, y: 4 }, data: {} }),
    ];
    const edges: Edge[] = [
      makeEdge({ id: "e1", source: "a", target: "b", sourceHandle: "out", targetHandle: "in" }),
    ];

    const result = serializeGraph(nodes, edges);

    expect(result).toEqual({
      nodes: [
        { id: "a", type: "prompt_template", position: { x: 1, y: 2 }, data: { foo: "bar" } },
        { id: "b", type: "llm_call", position: { x: 3, y: 4 }, data: {} },
      ],
      edges: [
        { id: "e1", source: "a", target: "b", sourceHandle: "out", targetHandle: "in" },
      ],
    });
  });

  it("strips UI-only node properties (selected, dragging, etc.)", () => {
    const nodes: Node[] = [
      makeNode({ id: "a", selected: true, dragging: true, width: 200, height: 80 } as Partial<Node>),
    ];

    const result = serializeGraph(nodes, []);

    expect(result.nodes[0]).not.toHaveProperty("selected");
    expect(result.nodes[0]).not.toHaveProperty("dragging");
    expect(result.nodes[0]).not.toHaveProperty("width");
    expect(result.nodes[0]).not.toHaveProperty("height");
    expect(Object.keys(result.nodes[0]).sort()).toEqual(["data", "id", "position", "type"]);
  });

  it("defaults a missing node type to 'default'", () => {
    const nodes: Node[] = [makeNode({ type: undefined })];

    const result = serializeGraph(nodes, []);

    expect(result.nodes[0].type).toBe("default");
  });

  it("normalizes missing handle ids to null", () => {
    const edges: Edge[] = [
      makeEdge({ sourceHandle: undefined, targetHandle: undefined } as Partial<Edge>),
    ];

    const result = serializeGraph([], edges);

    expect(result.edges[0].sourceHandle).toBeNull();
    expect(result.edges[0].targetHandle).toBeNull();
  });

  it("handles an empty graph", () => {
    const result = serializeGraph([], []);

    expect(result).toEqual({ nodes: [], edges: [] });
  });
});

describe("deserializeGraph", () => {
  it("converts a backend GraphConfig into React Flow nodes/edges", () => {
    const graph: GraphConfig = {
      nodes: [
        { id: "a", type: "prompt_template", position: { x: 5, y: 6 }, data: { foo: "bar" } },
      ],
      edges: [
        { id: "e1", source: "a", target: "b", sourceHandle: "out", targetHandle: null },
      ],
    };

    const { nodes, edges } = deserializeGraph(graph);

    expect(nodes).toEqual([
      { id: "a", type: "prompt_template", position: { x: 5, y: 6 }, data: { foo: "bar" } },
    ]);
    expect(edges).toEqual([
      {
        id: "e1",
        source: "a",
        target: "b",
        sourceHandle: "out",
        targetHandle: null,
        type: "smoothstep",
        animated: true,
      },
    ]);
  });

  it("handles an empty graph", () => {
    const { nodes, edges } = deserializeGraph({ nodes: [], edges: [] });

    expect(nodes).toEqual([]);
    expect(edges).toEqual([]);
  });
});

describe("round-tripping", () => {
  it("serialize -> deserialize -> serialize is stable and equivalent to the original graph shape", () => {
    const originalNodes: Node[] = [
      makeNode({
        id: "n1",
        type: "prompt_template",
        position: { x: 100, y: 200 },
        data: { template: "Hello {{name}}" },
      }),
      makeNode({
        id: "n2",
        type: "llm_call",
        position: { x: 300, y: 200 },
        data: { model: "gpt-4o", temperature: 0.7 },
      }),
      makeNode({
        id: "n3",
        type: "output",
        position: { x: 500, y: 200 },
        data: {},
      }),
    ];
    const originalEdges: Edge[] = [
      makeEdge({ id: "e1", source: "n1", target: "n2", sourceHandle: null, targetHandle: null }),
      makeEdge({ id: "e2", source: "n2", target: "n3", sourceHandle: "out", targetHandle: "in" }),
    ];

    // Round trip through the backend format and back.
    const graph = serializeGraph(originalNodes, originalEdges);
    const { nodes: rehydratedNodes, edges: rehydratedEdges } = deserializeGraph(graph);

    // Node identity, type, position and data must survive the round trip.
    expect(rehydratedNodes).toHaveLength(originalNodes.length);
    rehydratedNodes.forEach((node, i) => {
      expect(node.id).toBe(originalNodes[i].id);
      expect(node.type).toBe(originalNodes[i].type);
      expect(node.position).toEqual(originalNodes[i].position);
      expect(node.data).toEqual(originalNodes[i].data);
    });

    // Edge identity, source/target and handles must survive the round trip.
    expect(rehydratedEdges).toHaveLength(originalEdges.length);
    rehydratedEdges.forEach((edge, i) => {
      expect(edge.id).toBe(originalEdges[i].id);
      expect(edge.source).toBe(originalEdges[i].source);
      expect(edge.target).toBe(originalEdges[i].target);
      expect(edge.sourceHandle).toBe(originalEdges[i].sourceHandle ?? null);
      expect(edge.targetHandle).toBe(originalEdges[i].targetHandle ?? null);
    });

    // Re-serializing the rehydrated graph should produce the same backend payload,
    // confirming the round trip is stable (idempotent past the first cycle).
    const regraph = serializeGraph(rehydratedNodes, rehydratedEdges);
    expect(regraph.nodes).toEqual(graph.nodes);
    expect(regraph.edges).toEqual(graph.edges);
  });

  it("round-trips an empty graph without errors", () => {
    const graph = serializeGraph([], []);
    expect(graph).toEqual({ nodes: [], edges: [] });

    const { nodes, edges } = deserializeGraph(graph);
    expect(nodes).toEqual([]);
    expect(edges).toEqual([]);

    const regraph = serializeGraph(nodes, edges);
    expect(regraph).toEqual({ nodes: [], edges: [] });
  });
});
