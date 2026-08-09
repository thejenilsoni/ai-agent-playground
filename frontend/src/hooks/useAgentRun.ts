/** Hook for managing agent run lifecycle with WebSocket streaming */

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { WebSocketClient } from "@/lib/ws-client";
import { useAgentStore } from "@/stores/agent-store";
import type { StreamEvent } from "@/types/run";

/** Callbacks fired at the moment a run actually finishes or fails - not
 * derived after the fact from state, so callers can react to them (e.g.
 * to finalize a chat message) without needing an effect that watches for
 * state transitions. */
export interface AgentRunCallbacks {
  onError?: (message: string) => void;
  onComplete?: (finalOutput: string) => void;
}

export function useAgentRun() {
  const wsRef = useRef<WebSocketClient | null>(null);
  const [error, setError] = useState<string | null>(null);
  const {
    isRunning,
    streamingOutput,
    trace,
    currentRunId,
    apiKeys,
    setIsRunning,
    setCurrentRunId,
    appendStreamingOutput,
    setStreamingOutput,
    addTraceStep,
    clearRunState,
    setActiveNodeId,
  } = useAgentStore();

  const startRun = useCallback(
    async (agentId: string, input: string, callbacks?: AgentRunCallbacks) => {
      clearRunState();
      setError(null);
      setIsRunning(true);
      setStreamingOutput("");

      const ws = new WebSocketClient();
      wsRef.current = ws;

      ws.onEvent((event: StreamEvent) => {
        switch (event.type) {
          case "run_started":
            setCurrentRunId(event.run_id);
            break;

          case "node_start":
            setActiveNodeId(event.node_id);
            addTraceStep({
              node_id: event.node_id,
              node_type: event.node_type,
              step: event.step,
              status: "started",
            });
            break;

          case "token":
            appendStreamingOutput(event.delta);
            break;

          case "tool_call":
            addTraceStep({
              node_id: event.node_id,
              node_type: "tool",
              step: 0,
              status: "started",
              input_data: event.args,
            });
            break;

          case "tool_result":
            addTraceStep({
              node_id: event.node_id,
              node_type: "tool",
              step: 0,
              status: "completed",
              output_data: event.result,
            });
            break;

          case "node_complete":
            setActiveNodeId(null);
            addTraceStep({
              node_id: event.node_id,
              node_type: "",
              step: 0,
              status: "completed",
              output_data: event.output,
            });
            break;

          case "condition":
            addTraceStep({
              node_id: event.node_id,
              node_type: "condition",
              step: 0,
              status: "completed",
              output_data: { branch: event.branch },
            });
            break;

          case "error":
            addTraceStep({
              node_id: event.node_id || "",
              node_type: "",
              step: 0,
              status: "error",
              error: event.message,
            });
            setError(event.message);
            toast.error(`Agent run failed: ${event.message}`);
            callbacks?.onError?.(event.message);
            break;

          case "run_complete":
            setIsRunning(false);
            setActiveNodeId(null);
            callbacks?.onComplete?.(useAgentStore.getState().streamingOutput);
            break;
        }
      });

      ws.onError(() => {
        setError((prev) => {
          const next = prev ?? "Lost connection to the server.";
          if (next !== prev) {
            callbacks?.onError?.(next);
          }
          return next;
        });
        toast.error("Lost connection to the server while running the agent.");
        setIsRunning(false);
        setActiveNodeId(null);
      });

      ws.onClose(() => {
        setIsRunning(false);
        setActiveNodeId(null);
      });

      try {
        await ws.connect();
        ws.startRun(agentId, input, apiKeys);
      } catch (connectError) {
        console.error("Failed to connect WebSocket:", connectError);
        const message =
          "Could not connect to the agent backend. Is the server running?";
        setError(message);
        toast.error(message);
        setIsRunning(false);
        callbacks?.onError?.(message);
      }
    },
    [
      apiKeys,
      clearRunState,
      setIsRunning,
      setCurrentRunId,
      setStreamingOutput,
      appendStreamingOutput,
      addTraceStep,
      setActiveNodeId,
    ],
  );

  const cancelRun = useCallback(() => {
    if (currentRunId && wsRef.current) {
      wsRef.current.cancelRun(currentRunId);
    }
    setIsRunning(false);
    setActiveNodeId(null);
  }, [currentRunId, setIsRunning, setActiveNodeId]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      wsRef.current?.disconnect();
    };
  }, []);

  return {
    startRun,
    cancelRun,
    isRunning,
    streamingOutput,
    trace,
    currentRunId,
    error,
  };
}
