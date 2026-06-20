"use client";

import { useState } from "react";
import { PanelLeft, PanelRight } from "lucide-react";
import { ChatPanel } from "@/components/playground/ChatPanel";
import { TraceViewer } from "@/components/playground/TraceViewer";
import { Button } from "@/components/ui/button";

export default function PlaygroundPage() {
  const [showTrace, setShowTrace] = useState(true);

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center justify-between border-b px-4 py-2">
        <h1 className="text-lg font-semibold">Live Playground</h1>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setShowTrace(!showTrace)}
        >
          {showTrace ? (
            <PanelRight className="h-4 w-4" />
          ) : (
            <PanelLeft className="h-4 w-4" />
          )}
          <span className="ml-2">{showTrace ? "Hide Trace" : "Show Trace"}</span>
        </Button>
      </div>

      {/* Content */}
      <div className="flex flex-1 overflow-hidden">
        {/* Chat Panel */}
        <div className="flex-1">
          <ChatPanel />
        </div>

        {/* Trace Panel */}
        {showTrace && (
          <div className="w-80 border-l">
            <TraceViewer />
          </div>
        )}
      </div>
    </div>
  );
}
