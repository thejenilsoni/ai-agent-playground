"use client";

import { useCallback } from "react";
import type { Node } from "@xyflow/react";
import { X, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";

interface PropertyPanelProps {
  selectedNode: Node | null;
  onUpdateNode: (nodeId: string, data: Record<string, unknown>) => void;
  onDeleteNode: (nodeId: string) => void;
  onClose: () => void;
}

export function PropertyPanel({
  selectedNode,
  onUpdateNode,
  onDeleteNode,
  onClose,
}: PropertyPanelProps) {
  // Hooks must run unconditionally on every render, so the "nothing
  // selected" early return has to come after them - guard the derived
  // values and the callback body against a null selectedNode instead.
  const nodeType = selectedNode?.type || "unknown";
  const nodeData = (selectedNode?.data || {}) as Record<string, unknown>;

  const updateField = useCallback(
    (key: string, value: unknown) => {
      if (!selectedNode) return;
      onUpdateNode(selectedNode.id, { ...nodeData, [key]: value });
    },
    [selectedNode, nodeData, onUpdateNode],
  );

  if (!selectedNode) return null;

  return (
    <div className="flex h-full w-72 flex-col border-l bg-card">
      {/* Header */}
      <div className="flex items-center justify-between border-b px-3 py-2">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-[10px]">
            {nodeType}
          </Badge>
          <span className="text-sm font-medium truncate max-w-[140px]">
            {(nodeData.label as string) || selectedNode.id}
          </span>
        </div>
        <div className="flex gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="h-6 w-6"
            onClick={() => onDeleteNode(selectedNode.id)}
          >
            <Trash2 className="h-3 w-3 text-red-500" />
          </Button>
          <Button variant="ghost" size="icon" className="h-6 w-6" onClick={onClose}>
            <X className="h-3 w-3" />
          </Button>
        </div>
      </div>

      {/* Properties */}
      <ScrollArea className="flex-1">
        <div className="space-y-4 p-3">
          {/* Label (common to all nodes) */}
          <div>
            <Label className="text-xs">Label</Label>
            <Input
              value={(nodeData.label as string) || ""}
              onChange={(e) => updateField("label", e.target.value)}
              className="mt-1 h-8 text-xs"
            />
          </div>

          <Separator />

          {/* Node-specific fields */}
          {nodeType === "prompt_template" && (
            <>
              <div>
                <Label className="text-xs">Template</Label>
                <Textarea
                  value={(nodeData.template as string) || ""}
                  onChange={(e) => updateField("template", e.target.value)}
                  placeholder="Use {{input}} for variables..."
                  className="mt-1 min-h-[120px] text-xs font-mono"
                />
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Use {"{{input}}"} to insert the incoming text
                </p>
              </div>
            </>
          )}

          {nodeType === "llm_call" && (
            <>
              <div>
                <Label className="text-xs">Model</Label>
                <Input
                  value={(nodeData.model as string) || ""}
                  onChange={(e) => updateField("model", e.target.value)}
                  placeholder="openai/gpt-4o"
                  className="mt-1 h-8 text-xs"
                />
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Format: provider/model-name
                </p>
              </div>
              <div>
                <Label className="text-xs">System Prompt</Label>
                <Textarea
                  value={(nodeData.system_prompt as string) || ""}
                  onChange={(e) => updateField("system_prompt", e.target.value)}
                  placeholder="You are a helpful assistant."
                  className="mt-1 min-h-[80px] text-xs"
                />
              </div>
              <div>
                <Label className="text-xs">Temperature: {String(nodeData.temperature ?? 0.7)}</Label>
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={String(nodeData.temperature ?? 0.7)}
                  onChange={(e) => updateField("temperature", parseFloat(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
              <div>
                <Label className="text-xs">Max Tokens</Label>
                <Input
                  type="number"
                  value={String(nodeData.max_tokens ?? 2048)}
                  onChange={(e) => updateField("max_tokens", parseInt(e.target.value) || 2048)}
                  className="mt-1 h-8 text-xs"
                />
              </div>
            </>
          )}

          {nodeType === "tool" && (
            <>
              <div>
                <Label className="text-xs">Tool</Label>
                <select
                  className="mt-1 w-full rounded-md border bg-background px-3 py-1.5 text-xs"
                  value={(nodeData.tool_name as string) || "web_search"}
                  onChange={(e) => updateField("tool_name", e.target.value)}
                >
                  <option value="web_search">Web Search (DuckDuckGo)</option>
                  <option value="file_ops">File Operations</option>
                </select>
              </div>
            </>
          )}

          {nodeType === "rag_retriever" && (
            <>
              <div>
                <Label className="text-xs">Knowledge Base ID</Label>
                <Input
                  value={(nodeData.kb_id as string) || ""}
                  onChange={(e) => updateField("kb_id", e.target.value)}
                  placeholder="kb-uuid-here"
                  className="mt-1 h-8 text-xs"
                />
              </div>
              <div>
                <Label className="text-xs">Top K Results</Label>
                <Input
                  type="number"
                  value={String(nodeData.top_k ?? 5)}
                  onChange={(e) => updateField("top_k", parseInt(e.target.value) || 5)}
                  className="mt-1 h-8 text-xs"
                />
              </div>
              <div>
                <Label className="text-xs">Score Threshold</Label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={String(nodeData.score_threshold ?? 0.5)}
                  onChange={(e) => updateField("score_threshold", parseFloat(e.target.value))}
                  className="mt-1 w-full"
                />
                <p className="text-[10px] text-muted-foreground">
                  {String(nodeData.score_threshold ?? 0.5)}
                </p>
              </div>
            </>
          )}

          {nodeType === "condition" && (
            <>
              <div>
                <Label className="text-xs">Expression</Label>
                <Textarea
                  value={(nodeData.expression as string) || ""}
                  onChange={(e) => updateField("expression", e.target.value)}
                  placeholder='e.g. "error" not in output'
                  className="mt-1 min-h-[60px] text-xs font-mono"
                />
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Python expression that evaluates to True or False
                </p>
              </div>
            </>
          )}

          {nodeType === "output" && (
            <>
              <div>
                <Label className="text-xs">Output Format</Label>
                <select
                  className="mt-1 w-full rounded-md border bg-background px-3 py-1.5 text-xs"
                  value={(nodeData.format as string) || "markdown"}
                  onChange={(e) => updateField("format", e.target.value)}
                >
                  <option value="markdown">Markdown</option>
                  <option value="plain">Plain Text</option>
                  <option value="json">JSON</option>
                </select>
              </div>
            </>
          )}

          {nodeType === "multi_agent_router" && (
            <>
              <div>
                <Label className="text-xs">Strategy</Label>
                <select
                  className="mt-1 w-full rounded-md border bg-background px-3 py-1.5 text-xs"
                  value={(nodeData.strategy as string) || "sequential"}
                  onChange={(e) => updateField("strategy", e.target.value)}
                >
                  <option value="sequential">Sequential</option>
                  <option value="parallel">Parallel</option>
                  <option value="delegate">Delegate</option>
                </select>
              </div>
              <div>
                <Label className="text-xs">Agent IDs (comma-separated)</Label>
                <Textarea
                  value={((nodeData.agent_ids as string[]) || []).join(", ")}
                  onChange={(e) =>
                    updateField(
                      "agent_ids",
                      e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean),
                    )
                  }
                  placeholder="agent-id-1, agent-id-2"
                  className="mt-1 min-h-[60px] text-xs font-mono"
                />
              </div>
            </>
          )}

          {/* Description (common to all) */}
          <Separator />
          <div>
            <Label className="text-xs">Description</Label>
            <Textarea
              value={(nodeData.description as string) || ""}
              onChange={(e) => updateField("description", e.target.value)}
              placeholder="Optional description..."
              className="mt-1 min-h-[60px] text-xs"
            />
          </div>

          {/* Node ID (read-only) */}
          <div>
            <Label className="text-xs">Node ID</Label>
            <Input
              value={selectedNode.id}
              readOnly
              className="mt-1 h-8 text-xs font-mono bg-muted"
            />
          </div>
        </div>
      </ScrollArea>
    </div>
  );
}
