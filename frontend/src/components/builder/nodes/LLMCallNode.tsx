"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { Brain } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export const LLMCallNode = memo(function LLMCallNode({
  data,
  selected,
}: NodeProps) {
  const record = data as Record<string, unknown>;
  return (
    <Card
      className={`min-w-[220px] border-2 transition-colors ${
        selected ? "border-violet-500" : "border-border"
      }`}
    >
      <Handle type="target" position={Position.Left} id="input" className="!bg-violet-500 !w-3 !h-3" />
      <Handle type="target" position={Position.Left} id="context" className="!bg-violet-500 !w-3 !h-3" style={{ top: "70%" }} />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-violet-500/10">
            <Brain className="h-4 w-4 text-violet-500" />
          </div>
          <div>
            <p className="text-sm font-medium">LLM Call</p>
            <Badge variant="outline" className="text-[10px]">
              llm_call
            </Badge>
          </div>
        </div>
        <div className="space-y-1">
          <p className="text-xs text-muted-foreground">
            Model: <span className="text-foreground">{(record.model as string) || "gpt-4o"}</span>
          </p>
          <p className="text-xs text-muted-foreground">
            Temp: <span className="text-foreground">{(record.temperature as number) ?? 0.7}</span>
          </p>
        </div>
      </div>
      <Handle type="source" position={Position.Right} id="output" className="!bg-violet-500 !w-3 !h-3" />
      <Handle type="source" position={Position.Right} id="tool_call" className="!bg-orange-500 !w-3 !h-3" style={{ top: "70%" }} />
    </Card>
  );
});
