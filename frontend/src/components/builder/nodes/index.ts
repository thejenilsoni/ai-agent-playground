/** Node types registry for React Flow */

import { PromptTemplateNode } from "./PromptTemplateNode";
import { LLMCallNode } from "./LLMCallNode";
import { ToolNode } from "./ToolNode";
import {
  RAGRetrieverNode,
  ConditionNode,
  OutputNode,
  MultiAgentRouterNode,
} from "./OtherNodes";

export const nodeTypes = {
  prompt_template: PromptTemplateNode,
  llm_call: LLMCallNode,
  tool: ToolNode,
  rag_retriever: RAGRetrieverNode,
  condition: ConditionNode,
  output: OutputNode,
  multi_agent_router: MultiAgentRouterNode,
};

export const NODE_CATEGORIES = [
  {
    label: "Input",
    nodes: [
      { type: "prompt_template", label: "Prompt Template", description: "Define a prompt with variables" },
    ],
  },
  {
    label: "Processing",
    nodes: [
      { type: "llm_call", label: "LLM Call", description: "Call an LLM model" },
      { type: "tool", label: "Tool", description: "Execute a tool (web search, file ops)" },
      { type: "rag_retriever", label: "RAG Retriever", description: "Retrieve from knowledge base" },
      { type: "condition", label: "Condition", description: "Branch based on a condition" },
    ],
  },
  {
    label: "Output",
    nodes: [
      { type: "output", label: "Output", description: "Final output node" },
    ],
  },
  {
    label: "Advanced",
    nodes: [
      { type: "multi_agent_router", label: "Multi-Agent Router", description: "Route to multiple agents" },
    ],
  },
];
