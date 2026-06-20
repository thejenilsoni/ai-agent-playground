"use client";

import {
  ChevronRight,
  ChevronDown,
  CheckCircle2,
  XCircle,
  Loader2,
  Wrench,
} from "lucide-react";
import { useState } from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { useAgentStore } from "@/stores/agent-store";
import type { TraceStep } from "@/types/run";

export function TraceViewer() {
  const { trace } = useAgentStore();

  if (trace.length === 0) {
    return (
      <div className="flex h-full items-center justify-center p-4 text-center text-sm text-muted-foreground">
        No execution trace yet. Run an agent to see the trace.
      </div>
    );
  }

  return (
    <ScrollArea className="h-full">
      <div className="space-y-1 p-2">
        <h3 className="mb-2 text-sm font-semibold px-2">Execution Trace</h3>
        {trace.map((step, i) => (
          <TraceStepItem key={`${step.node_id}-${i}`} step={step} index={i} />
        ))}
      </div>
    </ScrollArea>
  );
}

function TraceStepItem({ step, index }: { step: TraceStep; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const hasDetails = step.input_data !== undefined || step.output_data !== undefined || step.error;

  const StatusIcon =
    step.status === "completed"
      ? CheckCircle2
      : step.status === "error"
        ? XCircle
        : Loader2;

  const iconColor =
    step.status === "completed"
      ? "text-green-500"
      : step.status === "error"
        ? "text-red-500"
        : "text-yellow-500 animate-spin";

  return (
    <div className="rounded border">
      <button
        className="flex w-full items-center gap-2 px-2 py-1.5 text-left text-sm hover:bg-muted/50"
        onClick={() => setExpanded(!expanded)}
      >
        {hasDetails ? (
          expanded ? (
            <ChevronDown className="h-3 w-3 shrink-0" />
          ) : (
            <ChevronRight className="h-3 w-3 shrink-0" />
          )
        ) : (
          <span className="w-3" />
        )}
        <StatusIcon className={`h-3.5 w-3.5 shrink-0 ${iconColor}`} />
        <span className="flex-1 truncate">{step.node_id}</span>
        {step.node_type && (
          <Badge variant="outline" className="text-[9px] shrink-0">
            {step.node_type}
          </Badge>
        )}
        {step.duration_ms !== undefined && step.duration_ms !== null && (
          <span className="text-[10px] text-muted-foreground shrink-0">
            {step.duration_ms}ms
          </span>
        )}
      </button>
      {expanded && hasDetails && (
        <div className="border-t px-3 py-2 text-xs space-y-2 bg-muted/30">
          {step.input_data != null && (
            <div>
              <span className="font-medium">Input:</span>
              <pre className="mt-1 overflow-x-auto rounded bg-background p-2 text-[10px]">
                {typeof step.input_data === "string"
                  ? step.input_data
                  : JSON.stringify(step.input_data, null, 2)}
              </pre>
            </div>
          )}
          {step.output_data != null && (
            <div>
              <span className="font-medium">Output:</span>
              <pre className="mt-1 overflow-x-auto rounded bg-background p-2 text-[10px]">
                {typeof step.output_data === "string"
                  ? step.output_data.slice(0, 500)
                  : JSON.stringify(step.output_data, null, 2)}
              </pre>
            </div>
          )}
          {step.error && (
            <div className="text-red-500">
              <span className="font-medium">Error:</span> {step.error}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
