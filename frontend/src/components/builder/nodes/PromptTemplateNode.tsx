"use client";

import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { FileText } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export const PromptTemplateNode = memo(function PromptTemplateNode({
  data,
  selected,
}: NodeProps) {
  return (
    <Card
      className={`min-w-[200px] border-2 transition-colors ${
        selected ? "border-violet-500" : "border-border"
      }`}
    >
      <Handle type="target" position={Position.Left} id="input" className="!bg-blue-500 !w-3 !h-3" />
      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-blue-500/10">
            <FileText className="h-4 w-4 text-blue-500" />
          </div>
          <div>
            <p className="text-sm font-medium">Prompt Template</p>
            <Badge variant="outline" className="text-[10px]">
              prompt_template
            </Badge>
          </div>
        </div>
        <p className="text-xs text-muted-foreground truncate">
          {(data as Record<string, unknown>).template as string || "{{input}}"}
        </p>
      </div>
      <Handle type="source" position={Position.Right} id="output" className="!bg-blue-500 !w-3 !h-3" />
    </Card>
  );
});
