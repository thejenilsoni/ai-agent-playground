/** Run-related type definitions */

export interface TraceStep {
  node_id: string;
  node_type: string;
  step: number;
  status: "started" | "completed" | "error";
  input_data?: unknown;
  output_data?: unknown;
  error?: string;
  duration_ms?: number;
}

export interface Run {
  id: string;
  agent_id: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  input_text: string | null;
  output_text: string | null;
  trace_json: TraceStep[] | null;
  llm_provider: string | null;
  llm_model: string | null;
  tokens_used: number | null;
  latency_ms: number | null;
  error_message: string | null;
  created_at: string;
}

export interface RunCreate {
  agent_id: string;
  input_text: string;
  api_keys?: Record<string, string>;
}

export interface RunCompareRequest {
  agent_ids: string[];
  input_text: string;
  api_keys?: Record<string, string>;
}

/** WebSocket streaming events */
export type StreamEvent =
  | { type: "run_started"; run_id: string }
  | { type: "node_start"; node_id: string; node_type: string; step: number }
  | { type: "token"; node_id: string; delta: string }
  | { type: "tool_call"; node_id: string; tool: string; args: Record<string, unknown> }
  | { type: "tool_result"; node_id: string; result: unknown }
  | { type: "node_complete"; node_id: string; output: string }
  | { type: "condition"; node_id: string; branch: string }
  | { type: "error"; node_id: string | null; message: string }
  | { type: "run_complete"; run_id: string; final_output: string; trace: TraceStep[] };
