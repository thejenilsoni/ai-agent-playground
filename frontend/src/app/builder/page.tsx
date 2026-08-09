"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { type Node, type Edge } from "@xyflow/react";
import { Save, Download, Upload, Trash2, Loader2, AlertCircle } from "lucide-react";
import { toast } from "sonner";
import { Canvas } from "@/components/builder/Canvas";
import { NodePalette } from "@/components/builder/NodePalette";
import { PropertyPanel } from "@/components/builder/PropertyPanel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { agentsApi } from "@/lib/api-client";
import { serializeGraph, deserializeGraph } from "@/lib/graph-serializer";

export default function BuilderPage() {
  return (
    <Suspense
      fallback={
        <div className="flex h-full items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        </div>
      }
    >
      <BuilderPageInner />
    </Suspense>
  );
}

function BuilderPageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const agentIdParam = searchParams.get("agentId");

  const [nodes, setNodes] = useState<Node[]>([]);
  const [edges, setEdges] = useState<Edge[]>([]);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [saveDialogOpen, setSaveDialogOpen] = useState(false);
  const [agentName, setAgentName] = useState("");
  const [agentDescription, setAgentDescription] = useState("");
  const [loadedAgentId, setLoadedAgentId] = useState<string | null>(null);
  // Lazily seeded from the initial agentId param so a spinner shows
  // immediately on first render when we know a fetch is coming, without
  // calling setState synchronously inside the effect body below.
  const [loadingAgent, setLoadingAgent] = useState(() => Boolean(agentIdParam));
  const [agentLoadError, setAgentLoadError] = useState<string | null>(null);

  // Load an existing agent onto the canvas when navigated with ?agentId=<id>
  useEffect(() => {
    if (!agentIdParam) return;
    let cancelled = false;
    agentsApi
      .get(agentIdParam)
      .then((agent) => {
        if (cancelled) return;
        const { nodes: loadedNodes, edges: loadedEdges } = deserializeGraph(agent.graph_json);
        setNodes(loadedNodes);
        setEdges(loadedEdges);
        setLoadedAgentId(agent.id);
        setAgentName(agent.name);
        setAgentDescription(agent.description || "");
      })
      .catch((err) => {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : "Failed to load agent";
        setAgentLoadError(message);
        toast.error(`Failed to load agent: ${message}`);
      })
      .finally(() => {
        if (!cancelled) setLoadingAgent(false);
      });
    return () => {
      cancelled = true;
    };
  }, [agentIdParam]);

  // Dismiss the load error and continue with a blank canvas
  const handleStartFresh = useCallback(() => {
    setAgentLoadError(null);
  }, []);

  // Find selected node from the nodes array
  const handleNodesChange = useCallback(
    (updatedNodes: Node[]) => {
      setNodes(updatedNodes);
      // Update selectedNode reference if it still exists
      if (selectedNode) {
        const updated = updatedNodes.find((n) => n.id === selectedNode.id);
        if (updated && updated.selected) {
          setSelectedNode(updated);
        } else if (!updated || !updated.selected) {
          // Keep selectedNode unless explicitly deselected
          const anySelected = updatedNodes.find((n) => n.selected);
          setSelectedNode(anySelected || null);
        }
      } else {
        const anySelected = updatedNodes.find((n) => n.selected);
        if (anySelected) setSelectedNode(anySelected);
      }
    },
    [selectedNode],
  );

  const handleUpdateNode = useCallback(
    (nodeId: string, data: Record<string, unknown>) => {
      setNodes((prev) =>
        prev.map((n) => (n.id === nodeId ? { ...n, data: { ...n.data, ...data } } : n)),
      );
      setSelectedNode((prev) =>
        prev?.id === nodeId ? { ...prev, data: { ...prev.data, ...data } } : prev,
      );
    },
    [],
  );

  const handleDeleteNode = useCallback(
    (nodeId: string) => {
      setNodes((prev) => prev.filter((n) => n.id !== nodeId));
      setEdges((prev) => prev.filter((e) => e.source !== nodeId && e.target !== nodeId));
      setSelectedNode(null);
      toast.info("Node deleted");
    },
    [],
  );

  const handleSave = useCallback(async () => {
    if (!agentName.trim()) {
      toast.error("Please enter a name for your agent");
      return;
    }

    try {
      const graph = serializeGraph(nodes, edges);
      if (loadedAgentId) {
        await agentsApi.update(loadedAgentId, {
          name: agentName,
          description: agentDescription || undefined,
          graph_json: graph,
        });
        toast.success("Agent updated successfully!");
      } else {
        const created = await agentsApi.create({
          name: agentName,
          description: agentDescription || undefined,
          graph_json: graph,
          agent_type: "text",
        });
        setLoadedAgentId(created.id);
        toast.success("Agent saved successfully!");
      }
      setSaveDialogOpen(false);
    } catch {
      toast.error("Failed to save agent");
    }
  }, [agentName, agentDescription, nodes, edges, loadedAgentId]);

  const handleExport = useCallback(() => {
    const graph = serializeGraph(nodes, edges);
    const blob = new Blob([JSON.stringify(graph, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `agent-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Agent exported!");
  }, [nodes, edges]);

  const handleImport = useCallback(() => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".json";
    input.onchange = async (e) => {
      const file = (e.target as HTMLInputElement).files?.[0];
      if (!file) return;
      try {
        const text = await file.text();
        const parsed = JSON.parse(text);
        const graphJson = parsed.graph_json || parsed;
        const { nodes: importedNodes, edges: importedEdges } = deserializeGraph(graphJson);
        setNodes(importedNodes);
        setEdges(importedEdges);
        toast.success("Agent imported!");
      } catch {
        toast.error("Invalid JSON file");
      }
    };
    input.click();
  }, []);

  const handleClear = useCallback(() => {
    setNodes([]);
    setEdges([]);
    setSelectedNode(null);
    toast.info("Canvas cleared");
  }, []);

  return (
    <div className="flex h-full flex-col">
      {/* Top Bar */}
      <div className="flex items-center justify-between border-b px-4 py-2">
        <h1 className="text-lg font-semibold">Visual Builder</h1>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleClear}>
            <Trash2 className="mr-2 h-4 w-4" />
            Clear
          </Button>
          <Button variant="outline" size="sm" onClick={handleImport}>
            <Upload className="mr-2 h-4 w-4" />
            Import
          </Button>
          <Button variant="outline" size="sm" onClick={handleExport}>
            <Download className="mr-2 h-4 w-4" />
            Export
          </Button>
          <Dialog open={saveDialogOpen} onOpenChange={setSaveDialogOpen}>
            <DialogTrigger render={<Button size="sm" />}>
              <Save className="mr-2 h-4 w-4" />
              Save Agent
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Save Agent</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 pt-4">
                <div>
                  <Label htmlFor="name">Name</Label>
                  <Input
                    id="name"
                    value={agentName}
                    onChange={(e) => setAgentName(e.target.value)}
                    placeholder="My Awesome Agent"
                  />
                </div>
                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    value={agentDescription}
                    onChange={(e) => setAgentDescription(e.target.value)}
                    placeholder="What does this agent do?"
                  />
                </div>
                <Button onClick={handleSave} className="w-full">
                  Save
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Builder Layout */}
      <div className="flex flex-1 overflow-hidden">
        <NodePalette />
        <div className="relative flex-1">
          {loadingAgent && (
            <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/60">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          )}
          {agentLoadError && (
            <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/80 p-4">
              <div className="max-w-sm rounded-lg border border-red-500/30 bg-background p-6 text-center shadow-sm">
                <AlertCircle className="mx-auto mb-3 h-8 w-8 text-red-500" />
                <p className="mb-1 font-medium">Couldn&apos;t load this agent</p>
                <p className="mb-4 text-sm text-muted-foreground">{agentLoadError}</p>
                <div className="flex justify-center gap-2">
                  <Button variant="outline" size="sm" onClick={handleStartFresh}>
                    Start Fresh
                  </Button>
                  <Button size="sm" onClick={() => router.push("/templates")}>
                    Back to Templates
                  </Button>
                </div>
              </div>
            </div>
          )}
          <Canvas
            nodes={nodes}
            edges={edges}
            onNodesChange={handleNodesChange}
            onEdgesChange={setEdges}
          />
        </div>
        {selectedNode && (
          <PropertyPanel
            selectedNode={selectedNode}
            onUpdateNode={handleUpdateNode}
            onDeleteNode={handleDeleteNode}
            onClose={() => setSelectedNode(null)}
          />
        )}
      </div>
    </div>
  );
}
