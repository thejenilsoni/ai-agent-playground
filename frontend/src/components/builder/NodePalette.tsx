"use client";

import { type DragEvent } from "react";
import { NODE_CATEGORIES } from "./nodes";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";

export function NodePalette() {
  const onDragStart = (event: DragEvent, nodeType: string) => {
    event.dataTransfer.setData("application/reactflow", nodeType);
    event.dataTransfer.effectAllowed = "move";
  };

  return (
    <div className="w-64 border-r bg-background">
      <div className="border-b p-4">
        <h2 className="text-sm font-semibold">Node Palette</h2>
        <p className="text-xs text-muted-foreground">Drag nodes to the canvas</p>
      </div>
      <ScrollArea className="h-[calc(100%-60px)]">
        <div className="space-y-4 p-4">
          {NODE_CATEGORIES.map((category) => (
            <div key={category.label}>
              <Badge variant="secondary" className="mb-2 text-[10px]">
                {category.label}
              </Badge>
              <div className="space-y-2">
                {category.nodes.map((node) => (
                  <div
                    key={node.type}
                    draggable
                    onDragStart={(e) => onDragStart(e, node.type)}
                    className="cursor-grab rounded-lg border p-3 transition-colors hover:border-violet-500/50 hover:bg-violet-500/5 active:cursor-grabbing"
                  >
                    <p className="text-sm font-medium">{node.label}</p>
                    <p className="text-xs text-muted-foreground">
                      {node.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}
