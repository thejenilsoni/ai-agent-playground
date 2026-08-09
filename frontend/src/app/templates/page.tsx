"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import {
  Search,
  Upload,
  Download,
  Trash2,
  Plus,
  FileJson,
  Star,
  Loader2,
  ExternalLink,
  CheckCircle2,
  Layers,
  Code2,
  BookOpen,
  Brain,
  Sparkles,
  FileText,
  MessageSquare,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { agentsApi, templatesApi } from "@/lib/api-client";
import type { Template } from "@/types/api";
import type { Agent } from "@/types/agent";
import { toast } from "sonner";

// Built-in template manifest
const BUILTIN_TEMPLATE_FILES = [
  {
    slug: "research-assistant",
    icon: BookOpen,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
  },
  {
    slug: "code-reviewer",
    icon: Code2,
    color: "text-violet-500",
    bg: "bg-violet-500/10",
  },
  {
    slug: "document-qa",
    icon: Brain,
    color: "text-emerald-500",
    bg: "bg-emerald-500/10",
  },
  {
    slug: "text-summarizer",
    icon: FileText,
    color: "text-amber-500",
    bg: "bg-amber-500/10",
  },
  {
    slug: "multi-agent-debate",
    icon: MessageSquare,
    color: "text-rose-500",
    bg: "bg-rose-500/10",
  },
  {
    slug: "smart-data-extractor",
    icon: Layers,
    color: "text-cyan-500",
    bg: "bg-cyan-500/10",
  },
];

interface BuiltinTemplate {
  slug: string;
  name: string;
  description: string;
  category: string;
  author: string;
  tags: string[];
  graph_json: Record<string, unknown>;
}

const CATEGORIES = [
  { key: "all", label: "All Templates" },
  { key: "research", label: "Research" },
  { key: "development", label: "Development" },
  { key: "rag", label: "RAG" },
  { key: "multi-agent", label: "Multi-Agent" },
  { key: "productivity", label: "Productivity" },
  { key: "custom", label: "Custom" },
];

// Skeleton card matching the template card layout, shown while templates load
function TemplateCardSkeleton() {
  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <Skeleton className="h-5 w-16 rounded-full" />
        </div>
        <Skeleton className="mt-3 h-5 w-2/3" />
        <div className="mt-2 space-y-1.5">
          <Skeleton className="h-3.5 w-full" />
          <Skeleton className="h-3.5 w-4/5" />
        </div>
      </CardHeader>
      <CardContent className="pb-2">
        <div className="flex flex-wrap gap-1">
          <Skeleton className="h-4 w-12 rounded-full" />
          <Skeleton className="h-4 w-14 rounded-full" />
          <Skeleton className="h-4 w-10 rounded-full" />
        </div>
        <Skeleton className="mt-2 h-3 w-24" />
      </CardContent>
      <CardFooter>
        <Skeleton className="h-8 w-full rounded-md" />
      </CardFooter>
    </Card>
  );
}

function TemplateCardSkeletonGrid({ count }: { count: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }).map((_, i) => (
        <TemplateCardSkeleton key={i} />
      ))}
    </div>
  );
}

export default function TemplatesPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [builtinTemplates, setBuiltinTemplates] = useState<BuiltinTemplate[]>([]);
  const [builtinLoading, setBuiltinLoading] = useState(true);

  // Import dialog
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [importJson, setImportJson] = useState("");
  const [importName, setImportName] = useState("");

  // Publish as template dialog
  const [publishDialogOpen, setPublishDialogOpen] = useState(false);
  const [publishAgentId, setPublishAgentId] = useState("");
  const [publishName, setPublishName] = useState("");
  const [publishDescription, setPublishDescription] = useState("");
  const [publishCategory, setPublishCategory] = useState("custom");

  // Fetch saved templates from backend
  const {
    data: savedTemplates = [],
    isLoading: savedLoading,
    isError: savedIsError,
    error: savedError,
    refetch: refetchSaved,
  } = useQuery({
    queryKey: ["templates"],
    queryFn: () => templatesApi.list(),
  });

  // Fetch agents for publish dialog
  const { data: agents = [] } = useQuery({
    queryKey: ["agents"],
    queryFn: agentsApi.list,
  });

  // Surface saved-template load failures; built-in templates load independently
  // from static files, so this only affects the "Saved Templates" section.
  useEffect(() => {
    if (savedIsError) {
      toast.error(
        savedError instanceof Error
          ? `Failed to load saved templates: ${savedError.message}`
          : "Failed to load saved templates. Is the backend running?",
      );
    }
  }, [savedIsError, savedError]);

  // Load built-in templates from public/
  useEffect(() => {
    const loadBuiltins = async () => {
      setBuiltinLoading(true);
      const loaded: BuiltinTemplate[] = [];
      for (const entry of BUILTIN_TEMPLATE_FILES) {
        try {
          const res = await fetch(`/templates/${entry.slug}.json`);
          if (res.ok) {
            const data = await res.json();
            loaded.push({ slug: entry.slug, ...data });
          }
        } catch {
          // skip failed loads
        }
      }
      setBuiltinTemplates(loaded);
      setBuiltinLoading(false);
    };
    loadBuiltins();
  }, []);

  // Import template mutation
  const importMutation = useMutation({
    mutationFn: async ({ graphJson, name }: { graphJson: Record<string, unknown>; name: string }) => {
      return agentsApi.create({
        name,
        description: `Imported from template`,
        graph_json: graphJson as unknown as Agent["graph_json"],
      });
    },
    onSuccess: (created) => {
      toast.success("Agent created from template!");
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      router.push(`/builder?agentId=${created.id}`);
    },
    onError: (err: Error) => {
      toast.error(`Import failed: ${err.message}`);
    },
  });

  // Import saved template mutation
  const importSavedMutation = useMutation({
    mutationFn: (templateId: string) => templatesApi.import(templateId),
    onSuccess: (created) => {
      toast.success("Agent created from saved template!");
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      router.push(`/builder?agentId=${created.id}`);
    },
    onError: (err: Error) => {
      toast.error(`Import failed: ${err.message}`);
    },
  });

  // Publish template mutation
  const publishMutation = useMutation({
    mutationFn: async () => {
      const agent = agents.find((a) => a.id === publishAgentId);
      if (!agent) throw new Error("Agent not found");
      return templatesApi.create({
        name: publishName,
        description: publishDescription,
        graph_json: agent.graph_json as unknown as Record<string, unknown>,
        category: publishCategory,
      });
    },
    onSuccess: () => {
      toast.success("Template published!");
      queryClient.invalidateQueries({ queryKey: ["templates"] });
      setPublishDialogOpen(false);
      setPublishName("");
      setPublishDescription("");
    },
    onError: (err: Error) => {
      toast.error(`Publish failed: ${err.message}`);
    },
  });

  // Delete template mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => templatesApi.delete(id),
    onSuccess: () => {
      toast.success("Template deleted");
      queryClient.invalidateQueries({ queryKey: ["templates"] });
    },
    onError: (err: Error) => {
      toast.error(`Delete failed: ${err.message}`);
    },
  });

  // Handle JSON file upload
  const handleFileUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const data = JSON.parse(event.target?.result as string);
        setImportJson(JSON.stringify(data, null, 2));
        setImportName(data.name || "Imported Agent");
      } catch {
        toast.error("Invalid JSON file");
      }
    };
    reader.readAsText(file);
    e.target.value = "";
  }, []);

  // Import from JSON text
  const handleImportFromJson = useCallback(() => {
    try {
      const data = JSON.parse(importJson);
      const graphJson = data.graph_json || data.graphJson || data;
      importMutation.mutate({
        graphJson,
        name: importName || data.name || "Imported Agent",
      });
      setImportDialogOpen(false);
      setImportJson("");
      setImportName("");
    } catch {
      toast.error("Invalid JSON. Please check the format.");
    }
  }, [importJson, importName, importMutation]);

  // Import from built-in template
  const handleImportBuiltin = useCallback(
    (template: BuiltinTemplate) => {
      importMutation.mutate({
        graphJson: template.graph_json,
        name: template.name,
      });
    },
    [importMutation],
  );

  // Filter templates
  const filteredBuiltins = useMemo(() => {
    return builtinTemplates.filter((t) => {
      const matchesSearch =
        !searchQuery ||
        t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        t.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
        t.tags.some((tag) => tag.toLowerCase().includes(searchQuery.toLowerCase()));
      const matchesCategory =
        selectedCategory === "all" || t.category === selectedCategory;
      return matchesSearch && matchesCategory;
    });
  }, [builtinTemplates, searchQuery, selectedCategory]);

  const filteredSaved = useMemo(() => {
    return savedTemplates.filter((t) => {
      const matchesSearch =
        !searchQuery ||
        t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (t.description || "").toLowerCase().includes(searchQuery.toLowerCase());
      const matchesCategory =
        selectedCategory === "all" || t.category === selectedCategory;
      return matchesSearch && matchesCategory;
    });
  }, [savedTemplates, searchQuery, selectedCategory]);

  const getBuiltinMeta = (slug: string) =>
    BUILTIN_TEMPLATE_FILES.find((f) => f.slug === slug);

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="border-b px-4 py-3">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h1 className="text-lg font-semibold">Template Gallery</h1>
            <p className="text-sm text-muted-foreground">
              Start quickly with pre-built templates or save your own
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setImportDialogOpen(true)}
            >
              <Upload className="mr-2 h-4 w-4" />
              Import JSON
            </Button>
            <Button
              size="sm"
              onClick={() => setPublishDialogOpen(true)}
              disabled={agents.length === 0}
            >
              <Plus className="mr-2 h-4 w-4" />
              Save as Template
            </Button>
          </div>
        </div>

        {/* Search + Categories */}
        <div className="flex items-center gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search templates..."
              className="pl-9"
            />
          </div>
          <div className="flex gap-1 overflow-x-auto">
            {CATEGORIES.map((cat) => (
              <Button
                key={cat.key}
                variant={selectedCategory === cat.key ? "default" : "ghost"}
                size="sm"
                onClick={() => setSelectedCategory(cat.key)}
                className="shrink-0"
              >
                {cat.label}
              </Button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <ScrollArea className="flex-1">
        <div className="space-y-6 p-4">
          {/* Built-in Templates */}
          {(builtinLoading || filteredBuiltins.length > 0) && (
            <section>
              <div className="flex items-center gap-2 mb-3">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <h2 className="text-sm font-semibold">Built-in Templates</h2>
                {!builtinLoading && <Badge variant="secondary">{filteredBuiltins.length}</Badge>}
              </div>
              {builtinLoading ? (
                <TemplateCardSkeletonGrid count={3} />
              ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {filteredBuiltins.map((template) => {
                  const meta = getBuiltinMeta(template.slug);
                  const Icon = meta?.icon || FileJson;
                  const iconColor = meta?.color || "text-gray-500";
                  const iconBg = meta?.bg || "bg-gray-500/10";
                  const nodeCount = (template.graph_json?.nodes as unknown[])?.length || 0;
                  const edgeCount = (template.graph_json?.edges as unknown[])?.length || 0;

                  return (
                    <Card
                      key={template.slug}
                      className="group transition-all hover:shadow-md hover:border-primary/30"
                    >
                      <CardHeader className="pb-2">
                        <div className="flex items-start justify-between">
                          <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${iconBg}`}>
                            <Icon className={`h-5 w-5 ${iconColor}`} />
                          </div>
                          <Badge variant="outline">{template.category}</Badge>
                        </div>
                        <CardTitle className="text-base mt-2">{template.name}</CardTitle>
                        <CardDescription className="line-clamp-2">
                          {template.description}
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="pb-2">
                        <div className="flex flex-wrap gap-1">
                          {template.tags.map((tag) => (
                            <Badge key={tag} variant="secondary" className="text-[10px]">
                              {tag}
                            </Badge>
                          ))}
                        </div>
                        <div className="mt-2 flex gap-3 text-xs text-muted-foreground">
                          <span>{nodeCount} nodes</span>
                          <span>{edgeCount} edges</span>
                        </div>
                      </CardContent>
                      <CardFooter>
                        <Button
                          size="sm"
                          className="w-full"
                          onClick={() => handleImportBuiltin(template)}
                          disabled={importMutation.isPending}
                        >
                          {importMutation.isPending ? (
                            <Loader2 className="mr-2 h-3 w-3 animate-spin" />
                          ) : (
                            <Download className="mr-2 h-3 w-3" />
                          )}
                          Use Template
                        </Button>
                      </CardFooter>
                    </Card>
                  );
                })}
              </div>
              )}
            </section>
          )}

          {/* Saved Templates */}
          {(savedLoading || savedIsError || filteredSaved.length > 0) && (
            <section>
              <div className="flex items-center gap-2 mb-3">
                <Star className="h-4 w-4 text-violet-500" />
                <h2 className="text-sm font-semibold">Saved Templates</h2>
                {!savedLoading && !savedIsError && (
                  <Badge variant="secondary">{filteredSaved.length}</Badge>
                )}
              </div>
              {savedLoading ? (
                <TemplateCardSkeletonGrid count={3} />
              ) : savedIsError ? (
                <div className="flex items-center justify-center gap-2 py-8 text-sm text-red-500">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>Failed to load saved templates.</span>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => refetchSaved()}
                    className="gap-1"
                  >
                    <RefreshCw className="h-3 w-3" />
                    Retry
                  </Button>
                </div>
              ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {filteredSaved.map((template) => {
                  const nodeCount = (template.graph_json?.nodes as unknown[])?.length || 0;
                  const edgeCount = (template.graph_json?.edges as unknown[])?.length || 0;

                  return (
                    <Card
                      key={template.id}
                      className="group transition-all hover:shadow-md"
                    >
                      <CardHeader className="pb-2">
                        <div className="flex items-start justify-between">
                          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-violet-500/10">
                            <FileJson className="h-5 w-5 text-violet-500" />
                          </div>
                          <div className="flex items-center gap-1">
                            <Badge variant="outline">{template.category}</Badge>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-7 w-7 opacity-0 group-hover:opacity-100 transition-opacity"
                              onClick={() => deleteMutation.mutate(template.id)}
                            >
                              <Trash2 className="h-3 w-3 text-red-500" />
                            </Button>
                          </div>
                        </div>
                        <CardTitle className="text-base mt-2">{template.name}</CardTitle>
                        <CardDescription className="line-clamp-2">
                          {template.description || "No description"}
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="pb-2">
                        <div className="flex gap-3 text-xs text-muted-foreground">
                          <span>{nodeCount} nodes</span>
                          <span>{edgeCount} edges</span>
                          <span>
                            <Download className="inline h-3 w-3 mr-0.5" />
                            {template.download_count}
                          </span>
                        </div>
                      </CardContent>
                      <CardFooter>
                        <Button
                          size="sm"
                          className="w-full"
                          onClick={() => importSavedMutation.mutate(template.id)}
                          disabled={importSavedMutation.isPending}
                        >
                          {importSavedMutation.isPending ? (
                            <Loader2 className="mr-2 h-3 w-3 animate-spin" />
                          ) : (
                            <Download className="mr-2 h-3 w-3" />
                          )}
                          Import as Agent
                        </Button>
                      </CardFooter>
                    </Card>
                  );
                })}
              </div>
              )}
            </section>
          )}

          {/* Empty state */}
          {!builtinLoading &&
            !savedLoading &&
            !savedIsError &&
            filteredBuiltins.length === 0 &&
            filteredSaved.length === 0 && (
              <div className="flex items-center justify-center py-12 text-center">
                <div>
                  <FileJson className="mx-auto mb-3 h-10 w-10 text-muted-foreground/40" />
                  <p className="text-lg font-medium">No templates found</p>
                  <p className="text-sm text-muted-foreground">
                    Try a different search or category, or save an agent as a template
                  </p>
                </div>
              </div>
            )}
        </div>
      </ScrollArea>

      {/* Import JSON Dialog */}
      <Dialog open={importDialogOpen} onOpenChange={setImportDialogOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Import Agent from JSON</DialogTitle>
            <DialogDescription>
              Paste a template JSON or upload a .json file to create a new agent
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4">
            <div>
              <Label htmlFor="import-file">Upload JSON File</Label>
              <Input
                id="import-file"
                type="file"
                accept=".json"
                onChange={handleFileUpload}
                className="mt-1"
              />
            </div>
            <div>
              <Label htmlFor="import-name">Agent Name</Label>
              <Input
                id="import-name"
                value={importName}
                onChange={(e) => setImportName(e.target.value)}
                placeholder="My Imported Agent"
                className="mt-1"
              />
            </div>
            <div>
              <Label htmlFor="import-json">Or paste JSON</Label>
              <Textarea
                id="import-json"
                value={importJson}
                onChange={(e) => setImportJson(e.target.value)}
                placeholder='{"nodes": [...], "edges": [...]}'
                className="mt-1 min-h-[150px] font-mono text-xs"
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setImportDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleImportFromJson} disabled={!importJson.trim()}>
              <Download className="mr-2 h-4 w-4" />
              Import
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Publish Template Dialog */}
      <Dialog open={publishDialogOpen} onOpenChange={setPublishDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Save Agent as Template</DialogTitle>
            <DialogDescription>
              Publish one of your agents as a reusable template
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4">
            <div>
              <Label>Select Agent</Label>
              <select
                className="mt-1 w-full rounded-md border bg-background px-3 py-2 text-sm"
                value={publishAgentId}
                onChange={(e) => {
                  setPublishAgentId(e.target.value);
                  const agent = agents.find((a) => a.id === e.target.value);
                  if (agent) setPublishName(agent.name);
                }}
              >
                <option value="">Choose an agent...</option>
                {agents.map((agent) => (
                  <option key={agent.id} value={agent.id}>
                    {agent.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <Label>Template Name</Label>
              <Input
                value={publishName}
                onChange={(e) => setPublishName(e.target.value)}
                placeholder="Template name"
                className="mt-1"
              />
            </div>
            <div>
              <Label>Description</Label>
              <Textarea
                value={publishDescription}
                onChange={(e) => setPublishDescription(e.target.value)}
                placeholder="What does this template do?"
                className="mt-1"
              />
            </div>
            <div>
              <Label>Category</Label>
              <select
                className="mt-1 w-full rounded-md border bg-background px-3 py-2 text-sm"
                value={publishCategory}
                onChange={(e) => setPublishCategory(e.target.value)}
              >
                <option value="custom">Custom</option>
                <option value="research">Research</option>
                <option value="development">Development</option>
                <option value="rag">RAG</option>
                <option value="multi-agent">Multi-Agent</option>
                <option value="productivity">Productivity</option>
              </select>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setPublishDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => publishMutation.mutate()}
              disabled={!publishAgentId || !publishName || publishMutation.isPending}
            >
              {publishMutation.isPending ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <CheckCircle2 className="mr-2 h-4 w-4" />
              )}
              Publish
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
