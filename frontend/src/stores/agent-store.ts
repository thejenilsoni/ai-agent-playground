/** Zustand store for global application state */

import { create } from "zustand";
import type { Agent } from "@/types/agent";
import type { TraceStep } from "@/types/run";

interface AgentState {
  // Agent list
  agents: Agent[];
  selectedAgent: Agent | null;
  setAgents: (agents: Agent[]) => void;
  setSelectedAgent: (agent: Agent | null) => void;

  // API Keys (stored in memory only, not persisted)
  apiKeys: Record<string, string>;
  setApiKey: (provider: string, key: string) => void;
  clearApiKeys: () => void;

  // Run state
  isRunning: boolean;
  currentRunId: string | null;
  streamingOutput: string;
  trace: TraceStep[];
  setIsRunning: (running: boolean) => void;
  setCurrentRunId: (id: string | null) => void;
  appendStreamingOutput: (text: string) => void;
  setStreamingOutput: (text: string) => void;
  addTraceStep: (step: TraceStep) => void;
  clearRunState: () => void;

  // Active node (for highlighting during execution)
  activeNodeId: string | null;
  setActiveNodeId: (id: string | null) => void;
}

export const useAgentStore = create<AgentState>((set) => ({
  // Agent list
  agents: [],
  selectedAgent: null,
  setAgents: (agents) => set({ agents }),
  setSelectedAgent: (agent) => set({ selectedAgent: agent }),

  // API Keys
  apiKeys: {},
  setApiKey: (provider, key) =>
    set((state) => ({
      apiKeys: { ...state.apiKeys, [provider]: key },
    })),
  clearApiKeys: () => set({ apiKeys: {} }),

  // Run state
  isRunning: false,
  currentRunId: null,
  streamingOutput: "",
  trace: [],
  setIsRunning: (running) => set({ isRunning: running }),
  setCurrentRunId: (id) => set({ currentRunId: id }),
  appendStreamingOutput: (text) =>
    set((state) => ({
      streamingOutput: state.streamingOutput + text,
    })),
  setStreamingOutput: (text) => set({ streamingOutput: text }),
  addTraceStep: (step) =>
    set((state) => ({
      trace: [...state.trace, step],
    })),
  clearRunState: () =>
    set({
      isRunning: false,
      currentRunId: null,
      streamingOutput: "",
      trace: [],
      activeNodeId: null,
    }),

  // Active node
  activeNodeId: null,
  setActiveNodeId: (id) => set({ activeNodeId: id }),
}));
