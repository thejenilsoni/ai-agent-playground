/** Hook for managing agent run lifecycle with WebSocket streaming */

import { useCallback, useEffect, useRef } from "react";
import { WebSocketClient } from "@/lib/ws-client";
import { useAgentStore } from "@/stores/agent-store";
import type { StreamEvent } from "@/types/run";

export function useAgentRun() {
  const wsRef = useRef<WebSocketClient | null>(null);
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
    async (agentId: string, input: string) => {
      clearRunState();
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
            break;

          case "run_complete":
            setIsRunning(false);
            setActiveNodeId(null);
            break;
        }
      });

      ws.onError(() => {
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
      } catch (error) {
        console.error("Failed to connect WebSocket:", error);
        setIsRunning(false);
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
  };
}
