"use client";

import { useCallback, useEffect, useRef, type DragEvent } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Node,
  type Edge,
  type NodeChange,
  type EdgeChange,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { nodeTypes } from "./nodes";

const initialNodes: Node[] = [];
const initialEdges: Edge[] = [];

interface CanvasProps {
  nodes?: Node[];
  edges?: Edge[];
  onNodesChange?: (nodes: Node[]) => void;
  onEdgesChange?: (edges: Edge[]) => void;
  activeNodeId?: string | null;
}

export function Canvas({
  nodes: externalNodes,
  edges: externalEdges,
  onNodesChange,
  onEdgesChange,
  activeNodeId,
}: CanvasProps) {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [nodes, setNodes, onNodesChangeInternal] = useNodesState(externalNodes || initialNodes);
  const [edges, setEdges, onEdgesChangeInternal] = useEdgesState(externalEdges || initialEdges);
  const instanceRef = useRef<{ screenToFlowPosition: (pos: { x: number; y: number }) => { x: number; y: number } } | null>(null);

  // useNodesState/useEdgesState only consume their initial argument once, on
  // mount — they don't re-derive from the nodes/edges props on later
  // renders. When the parent wholesale-replaces the graph (loading an agent,
  // importing JSON, clearing), sync that replacement into internal state
  // here so the canvas actually reflects it.
  const prevExternalNodesRef = useRef(externalNodes);
  useEffect(() => {
    if (externalNodes && externalNodes !== prevExternalNodesRef.current) {
      prevExternalNodesRef.current = externalNodes;
      setNodes(externalNodes);
    }
  }, [externalNodes, setNodes]);

  const prevExternalEdgesRef = useRef(externalEdges);
  useEffect(() => {
    if (externalEdges && externalEdges !== prevExternalEdgesRef.current) {
      prevExternalEdgesRef.current = externalEdges;
      setEdges(externalEdges);
    }
  }, [externalEdges, setEdges]);

  const onConnect = useCallback(
    (params: Connection) => {
      setEdges((eds) =>
        addEdge(
          {
            ...params,
            type: "smoothstep",
            animated: true,
            style: { stroke: "hsl(var(--primary))", strokeWidth: 2 },
          },
          eds,
        ),
      );
    },
    [setEdges],
  );

  const onDragOver = useCallback((event: DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (event: DragEvent) => {
      event.preventDefault();

      const type = event.dataTransfer.getData("application/reactflow");
      if (!type || !instanceRef.current) return;

      const position = instanceRef.current.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });

      const newNode: Node = {
        id: `${type}_${Date.now()}`,
        type,
        position,
        data: getDefaultData(type),
      };

      setNodes((nds) => [...nds, newNode]);
    },
    [setNodes],
  );

  const onNodesChangeWrapper = useCallback(
    (changes: NodeChange[]) => {
      onNodesChangeInternal(changes);
    },
    [onNodesChangeInternal],
  );

  const onEdgesChangeWrapper = useCallback(
    (changes: EdgeChange[]) => {
      onEdgesChangeInternal(changes);
    },
    [onEdgesChangeInternal],
  );

  // Notify the parent after nodes/edges actually change, instead of calling
  // its setState from inside a setNodes/setEdges updater (which runs during
  // React's render phase and triggers "Cannot update a component while
  // rendering a different component").
  useEffect(() => {
    onNodesChange?.(nodes);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes]);

  useEffect(() => {
    onEdgesChange?.(edges);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [edges]);

  // Apply active node styling
  const styledNodes = activeNodeId
    ? nodes.map((node) => ({
        ...node,
        className: node.id === activeNodeId ? "ring-2 ring-violet-500 ring-offset-2 rounded-lg" : "",
      }))
    : nodes;

  return (
    <div ref={reactFlowWrapper} className="h-full w-full">
      <ReactFlow
        nodes={styledNodes}
        edges={edges}
        onNodesChange={onNodesChangeWrapper}
        onEdgesChange={onEdgesChangeWrapper}
        onConnect={onConnect}
        onInit={(instance) => {
          instanceRef.current = instance as unknown as typeof instanceRef.current;
        }}
        onDrop={onDrop}
        onDragOver={onDragOver}
        nodeTypes={nodeTypes}
        defaultEdgeOptions={{
          type: "smoothstep",
          animated: true,
          style: { stroke: "hsl(var(--primary))", strokeWidth: 2 },
        }}
        fitView
        snapToGrid
        snapGrid={[15, 15]}
        className="bg-background"
      >
        <Background gap={15} size={1} />
        <Controls />
        <MiniMap
          nodeStrokeWidth={3}
          className="!bg-background !border"
        />
      </ReactFlow>
    </div>
  );
}

function getDefaultData(type: string): Record<string, unknown> {
  switch (type) {
    case "prompt_template":
      return { template: "Research the following: {{input}}", variables: ["input"] };
    case "llm_call":
      return { provider: "openai", model: "gpt-4o", temperature: 0.7, max_tokens: 2048, system_prompt: "You are a helpful assistant." };
    case "tool":
      return { tool_name: "web_search", config: { max_results: 5 } };
    case "rag_retriever":
      return { kb_id: "", top_k: 5, score_threshold: 0.7 };
    case "condition":
      return { field: "input", operator: "contains", value: "" };
    case "output":
      return { format: "markdown" };
    case "multi_agent_router":
      return { strategy: "sequential", agent_ids: [] };
    default:
      return {};
  }
}
