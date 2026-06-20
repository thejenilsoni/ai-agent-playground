/** Agent-related type definitions */

export type NodeType =
  | "prompt_template"
  | "llm_call"
  | "tool"
  | "rag_retriever"
  | "condition"
  | "output"
  | "multi_agent_router";

export type AgentType = "text" | "tool_using" | "multi_agent" | "rag";

export interface NodePosition {
  x: number;
  y: number;
}

export interface NodeConfig {
  id: string;
  type: NodeType;
  position: NodePosition;
  data: Record<string, unknown>;
}

export interface EdgeConfig {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string | null;
  targetHandle?: string | null;
}

export interface GraphConfig {
  nodes: NodeConfig[];
  edges: EdgeConfig[];
}

export interface Agent {
  id: string;
  name: string;
  description: string | null;
  graph_json: GraphConfig;
  agent_type: AgentType;
  created_at: string;
  updated_at: string;
  is_template: boolean;
  tags: string[];
}

export interface AgentCreate {
  name: string;
  description?: string;
  graph_json: GraphConfig;
  agent_type?: AgentType;
  tags?: string[];
}

export interface AgentUpdate {
  name?: string;
  description?: string;
  graph_json?: GraphConfig;
  agent_type?: AgentType;
  tags?: string[];
}
