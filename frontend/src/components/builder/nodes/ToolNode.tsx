"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { Wrench } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export const ToolNode = memo(function ToolNode({ data, selected }: NodeProps) {
  const record = data as Record<string, unknown>;
  return (
    <Card className={`min-w-[200px] border-2 transition-colors ${selected ? "border-violet-500" : "border-border"}`}>
      <Handle type="target" position={Position.Left} id="input" className="!bg-orange-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-orange-500/10">
            <Wrench className="h-4 w-4 text-orange-500" />
          </div>
          <div>
            <p className="text-sm font-medium">Tool</p>
            <Badge variant="outline" className="text-[10px]">tool</Badge>
          </div>
        </div>
        <p className="text-xs text-muted-foreground">
          {(record.tool_name as string) || "web_search"}
        </p>
      </div>
      <Handle type="source" position={Position.Right} id="result" className="!bg-orange-500 !w-3 !h-3" />
    </Card>
  );
});
