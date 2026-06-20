"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { Database, GitBranch, ArrowRight, Users } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

// RAG Retriever Node
export const RAGRetrieverNode = memo(function RAGRetrieverNode({ data, selected }: NodeProps) {
  const record = data as Record<string, unknown>;
  return (
    <Card className={`min-w-[200px] border-2 transition-colors ${selected ? "border-violet-500" : "border-border"}`}>
      <Handle type="target" position={Position.Left} id="query" className="!bg-green-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-green-500/10">
            <Database className="h-4 w-4 text-green-500" />
          </div>
          <div>
            <p className="text-sm font-medium">RAG Retriever</p>
            <Badge variant="outline" className="text-[10px]">rag_retriever</Badge>
          </div>
        </div>
        <p className="text-xs text-muted-foreground">
          Top K: {(record.top_k as number) || 5}
        </p>
      </div>
      <Handle type="source" position={Position.Right} id="context" className="!bg-green-500 !w-3 !h-3" />
    </Card>
  );
});

// Condition Node
export const ConditionNode = memo(function ConditionNode({ data, selected }: NodeProps) {
  const record = data as Record<string, unknown>;
  return (
    <Card className={`min-w-[200px] border-2 transition-colors ${selected ? "border-violet-500" : "border-border"}`}>
      <Handle type="target" position={Position.Left} id="input" className="!bg-yellow-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-yellow-500/10">
            <GitBranch className="h-4 w-4 text-yellow-500" />
          </div>
          <div>
            <p className="text-sm font-medium">Condition</p>
            <Badge variant="outline" className="text-[10px]">condition</Badge>
          </div>
        </div>
        <p className="text-xs text-muted-foreground">
          {(record.operator as string) || "contains"} &quot;{(record.value as string) || ""}&quot;
        </p>
      </div>
      <Handle type="source" position={Position.Right} id="true" className="!bg-green-500 !w-3 !h-3" style={{ top: "30%" }} />
      <Handle type="source" position={Position.Right} id="false" className="!bg-red-500 !w-3 !h-3" style={{ top: "70%" }} />
    </Card>
  );
});

// Output Node
export const OutputNode = memo(function OutputNode({ data, selected }: NodeProps) {
  const record = data as Record<string, unknown>;
  return (
    <Card className={`min-w-[180px] border-2 transition-colors ${selected ? "border-violet-500" : "border-border"}`}>
      <Handle type="target" position={Position.Left} id="input" className="!bg-emerald-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-emerald-500/10">
            <ArrowRight className="h-4 w-4 text-emerald-500" />
          </div>
          <div>
            <p className="text-sm font-medium">Output</p>
            <Badge variant="outline" className="text-[10px]">{(record.format as string) || "markdown"}</Badge>
          </div>
        </div>
      </div>
    </Card>
  );
});

// Multi-Agent Router Node
export const MultiAgentRouterNode = memo(function MultiAgentRouterNode({ data, selected }: NodeProps) {
  const record = data as Record<string, unknown>;
  const agentIds = (record.agent_ids as string[]) || [];
  return (
    <Card className={`min-w-[220px] border-2 transition-colors ${selected ? "border-violet-500" : "border-border"}`}>
      <Handle type="target" position={Position.Left} id="input" className="!bg-indigo-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-indigo-500/10">
            <Users className="h-4 w-4 text-indigo-500" />
          </div>
          <div>
            <p className="text-sm font-medium">Multi-Agent</p>
            <Badge variant="outline" className="text-[10px]">{(record.strategy as string) || "sequential"}</Badge>
          </div>
        </div>
        <p className="text-xs text-muted-foreground">
          {agentIds.length} agent{agentIds.length !== 1 ? "s" : ""}
        </p>
      </div>
      {agentIds.map((_, i) => (
        <Handle
          key={i}
          type="source"
          position={Position.Right}
          id={`agent_${i}`}
          className="!bg-indigo-500 !w-3 !h-3"
          style={{ top: `${30 + i * 20}%` }}
        />
      ))}
    </Card>
  );
});
