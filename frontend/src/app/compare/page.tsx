"use client";

import { useState, useCallback, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Play, Square, Loader2, AlertCircle, RefreshCw } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { agentsApi, runsApi } from "@/lib/api-client";
import { useAgentStore } from "@/stores/agent-store";

interface CompareResult {
  agentId: string;
  agentName: string;
  output: string;
  tokensUsed: number | null;
  latencyMs: number | null;
  error: string | null;
}

export default function ComparePage() {
  const [input, setInput] = useState("");
  const [results, setResults] = useState<CompareResult[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const { apiKeys } = useAgentStore();

  const {
    data: agents = [],
    isLoading: agentsLoading,
    isError: agentsIsError,
    error: agentsError,
    refetch: refetchAgents,
  } = useQuery({
    queryKey: ["agents"],
    queryFn: agentsApi.list,
  });

  useEffect(() => {
    if (agentsIsError) {
      toast.error(
        agentsError instanceof Error
          ? `Failed to load agents: ${agentsError.message}`
          : "Failed to load agents. Is the backend running?",
      );
    }
  }, [agentsIsError, agentsError]);

  const [selectedAgentIds, setSelectedAgentIds] = useState<string[]>([]);

  const toggleAgent = (agentId: string) => {
    setSelectedAgentIds((prev) =>
      prev.includes(agentId)
        ? prev.filter((id) => id !== agentId)
        : prev.length < 4
          ? [...prev, agentId]
          : prev,
    );
  };

  const handleCompare = useCallback(async () => {
    if (!input.trim() || selectedAgentIds.length < 2) return;

    setIsRunning(true);
    setResults([]);

    const promises = selectedAgentIds.map(async (agentId) => {
      const agent = agents.find((a) => a.id === agentId);
      try {
        const run = await runsApi.create({
          agent_id: agentId,
          input_text: input,
          api_keys: apiKeys,
        });

        return {
          agentId,
          agentName: agent?.name || agentId.slice(0, 8),
          output: run.output_text || "",
          tokensUsed: run.tokens_used,
          latencyMs: run.latency_ms,
          error: run.error_message,
        };
      } catch (error) {
        return {
          agentId,
          agentName: agent?.name || agentId.slice(0, 8),
          output: "",
          tokensUsed: null,
          latencyMs: null,
          error: error instanceof Error ? error.message : "Unknown error",
        };
      }
    });

    const allResults = await Promise.all(promises);
    setResults(allResults);
    setIsRunning(false);

    const failedCount = allResults.filter((r) => r.error).length;
    if (failedCount === allResults.length) {
      toast.error("All agents failed to run. Is the backend running?");
    } else if (failedCount > 0) {
      toast.error(`${failedCount} of ${allResults.length} agent(s) failed to run`);
    }
  }, [input, selectedAgentIds, agents, apiKeys]);

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="border-b px-4 py-2">
        <h1 className="text-lg font-semibold mb-2">Compare Agents</h1>
        <p className="text-sm text-muted-foreground">
          Select 2-4 agents and compare their outputs on the same input
        </p>
      </div>

      {/* Agent Selection */}
      <div className="border-b px-4 py-3">
        {agentsLoading ? (
          <div className="flex flex-wrap gap-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-8 w-24 rounded-md" />
            ))}
          </div>
        ) : agentsIsError ? (
          <div className="flex items-center gap-2 text-sm text-red-500">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>Failed to load agents.</span>
            <Button variant="outline" size="sm" onClick={() => refetchAgents()} className="gap-1">
              <RefreshCw className="h-3 w-3" />
              Retry
            </Button>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {agents.map((agent) => (
              <Button
                key={agent.id}
                variant={selectedAgentIds.includes(agent.id) ? "default" : "outline"}
                size="sm"
                onClick={() => toggleAgent(agent.id)}
                disabled={!selectedAgentIds.includes(agent.id) && selectedAgentIds.length >= 4}
              >
                {agent.name}
              </Button>
            ))}
            {agents.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No agents found. Create some in the Builder first.
              </p>
            )}
          </div>
        )}
        <Badge variant="secondary" className="mt-2">
          {selectedAgentIds.length}/4 selected
        </Badge>
      </div>

      {/* Input */}
      <div className="border-b px-4 py-3">
        <div className="flex gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Enter the same prompt for all agents..."
            className="min-h-[80px] resize-none"
          />
          <Button
            onClick={handleCompare}
            disabled={selectedAgentIds.length < 2 || !input.trim() || isRunning}
            className="self-end"
          >
            {isRunning ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Play className="mr-2 h-4 w-4" />
            )}
            Compare
          </Button>
        </div>
      </div>

      {/* Results */}
      <ScrollArea className="flex-1">
        <div className="grid gap-4 p-4" style={{ gridTemplateColumns: `repeat(${Math.max(results.length, 1)}, 1fr)` }}>
          {isRunning &&
            selectedAgentIds.map((id) => (
              <Card key={id}>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">
                    {agents.find((a) => a.id === id)?.name || id.slice(0, 8)}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <Skeleton className="h-20 w-full" />
                </CardContent>
              </Card>
            ))}
          {results.map((result) => (
            <Card key={result.agentId}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center justify-between">
                  {result.agentName}
                  {result.error && <Badge variant="destructive">Error</Badge>}
                </CardTitle>
                <div className="flex gap-2 text-xs text-muted-foreground">
                  {result.tokensUsed !== null && (
                    <span>{result.tokensUsed} tokens</span>
                  )}
                  {result.latencyMs !== null && (
                    <span>{result.latencyMs}ms</span>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {result.error ? (
                  <p className="text-sm text-red-500">{result.error}</p>
                ) : (
                  <div className="prose prose-sm dark:prose-invert max-w-none">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {result.output}
                    </ReactMarkdown>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
          {!isRunning && results.length === 0 && (
            <div className="col-span-full flex items-center justify-center py-12 text-center text-muted-foreground">
              <div>
                <p className="text-lg font-medium">No results yet</p>
                <p className="text-sm">Select agents and enter a prompt to compare</p>
              </div>
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  );
}
