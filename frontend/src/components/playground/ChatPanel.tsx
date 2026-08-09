"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { useQuery } from "@tanstack/react-query";
import { Send, Square, Loader2, AlertCircle, RefreshCw } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { agentsApi } from "@/lib/api-client";
import { useAgentRun } from "@/hooks/useAgentRun";
import { useAgentStore } from "@/stores/agent-store";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  isError?: boolean;
}

export function ChatPanel() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { selectedAgent, setSelectedAgent } = useAgentStore();
  const { startRun, cancelRun, isRunning, streamingOutput } = useAgentRun();

  // Fetch agents for selector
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

  // Surface agent list load failures
  useEffect(() => {
    if (agentsIsError) {
      toast.error(
        agentsError instanceof Error
          ? `Failed to load agents: ${agentsError.message}`
          : "Failed to load agents. Is the backend running?",
      );
    }
  }, [agentsIsError, agentsError]);

  // Auto-select first agent
  useEffect(() => {
    if (agents.length > 0 && !selectedAgent) {
      setSelectedAgent(agents[0]);
    }
  }, [agents, selectedAgent, setSelectedAgent]);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingOutput]);

  // Turn a failed run into a visible chat message instead of a stuck spinner.
  // Fired directly from useAgentRun at the moment a run actually errors,
  // rather than from an effect watching for an error-state transition.
  const handleRunError = useCallback((message: string) => {
    setMessages((prev) => {
      if (prev.length === 0) return prev;
      const last = prev[prev.length - 1];
      if (last.role === "assistant" && !last.content) {
        return [...prev.slice(0, -1), { role: "assistant", content: message, isError: true }];
      }
      return prev;
    });
  }, []);

  // Replace the "thinking" placeholder with the final assistant output.
  // Fired directly from useAgentRun when the run completes, rather than
  // from an effect watching for streamingOutput/isRunning to settle.
  const handleRunComplete = useCallback((finalOutput: string) => {
    if (!finalOutput) return;
    setMessages((prev) => [
      ...prev.slice(0, -1), // Remove the "thinking" message
      { role: "assistant", content: finalOutput },
    ]);
  }, []);

  const handleSend = async () => {
    if (!input.trim() || !selectedAgent || isRunning) return;

    const userMessage: ChatMessage = { role: "user", content: input };
    const thinkingMessage: ChatMessage = { role: "assistant", content: "" };
    setMessages((prev) => [...prev, userMessage, thinkingMessage]);
    setInput("");

    await startRun(selectedAgent.id, input, {
      onError: handleRunError,
      onComplete: handleRunComplete,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Agent Selector */}
      <div className="flex items-center gap-2 border-b px-4 py-2">
        <span className="text-sm text-muted-foreground shrink-0">Agent:</span>
        {agentsLoading ? (
          <Skeleton className="h-8 flex-1" />
        ) : agentsIsError ? (
          <div className="flex flex-1 items-center gap-2 text-sm text-red-500">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>Failed to load agents.</span>
            <Button variant="outline" size="sm" onClick={() => refetchAgents()} className="gap-1">
              <RefreshCw className="h-3 w-3" />
              Retry
            </Button>
          </div>
        ) : (
          <select
            className="flex-1 rounded-md border bg-background px-3 py-1.5 text-sm"
            value={selectedAgent?.id || ""}
            onChange={(e) => {
              const agent = agents.find((a) => a.id === e.target.value);
              setSelectedAgent(agent || null);
            }}
          >
            <option value="">
              {agents.length === 0 ? "No agents found - create one in the Builder" : "Select an agent..."}
            </option>
            {agents.map((agent) => (
              <option key={agent.id} value={agent.id}>
                {agent.name}
              </option>
            ))}
          </select>
        )}
        {selectedAgent && (
          <Badge variant="outline">{selectedAgent.agent_type}</Badge>
        )}
      </div>

      {/* Messages */}
      <ScrollArea className="flex-1 p-4">
        <div className="mx-auto max-w-3xl space-y-4">
          {messages.length === 0 && (
            <div className="flex h-full items-center justify-center text-center">
              <div>
                <p className="text-lg font-medium">Start a conversation</p>
                <p className="text-sm text-muted-foreground">
                  Select an agent and type a message to begin
                </p>
              </div>
            </div>
          )}
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <Card
                className={`max-w-[80%] ${
                  msg.role === "user"
                    ? "bg-violet-500 text-white"
                    : msg.isError
                      ? "border-red-500/50 bg-red-500/10"
                      : "bg-muted"
                }`}
              >
                <CardContent className="p-3">
                  {msg.role === "assistant" && !msg.content ? (
                    <div className="flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span className="text-sm">Thinking...</span>
                    </div>
                  ) : msg.isError ? (
                    <div className="flex items-start gap-2 text-sm text-red-500">
                      <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                      <span>{msg.content}</span>
                    </div>
                  ) : (
                    <div className="prose prose-sm dark:prose-invert max-w-none">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {msg.content}
                      </ReactMarkdown>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>
      </ScrollArea>

      {/* Input */}
      <div className="border-t p-4">
        <div className="mx-auto flex max-w-3xl gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type a message... (Enter to send, Shift+Enter for new line)"
            className="min-h-[60px] resize-none"
            disabled={isRunning}
          />
          {isRunning ? (
            <Button variant="destructive" onClick={cancelRun} className="self-end">
              <Square className="h-4 w-4" />
            </Button>
          ) : (
            <Button onClick={handleSend} disabled={!input.trim() || !selectedAgent} className="self-end">
              <Send className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
