"use client";

import Link from "next/link";
import {
  Bot,
  Workflow,
  MessageSquare,
  GitCompare,
  FileJson,
  Plus,
  ArrowRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const features = [
  {
    title: "Visual Builder",
    description: "Drag and drop nodes to build AI agent workflows visually",
    icon: Workflow,
    href: "/builder",
    color: "from-blue-500 to-cyan-500",
  },
  {
    title: "Live Playground",
    description: "Test your agents in real-time with streaming responses",
    icon: MessageSquare,
    href: "/playground",
    color: "from-violet-500 to-purple-500",
  },
  {
    title: "Compare Agents",
    description: "Run multiple agents side-by-side and compare their outputs",
    icon: GitCompare,
    href: "/compare",
    color: "from-orange-500 to-red-500",
  },
  {
    title: "Templates",
    description: "Start from pre-built templates or share your own creations",
    icon: FileJson,
    href: "/templates",
    color: "from-green-500 to-emerald-500",
  },
];

export default function DashboardPage() {
  return (
    <div className="container mx-auto max-w-6xl p-8">
      {/* Hero Section */}
      <div className="mb-12 text-center">
        <Badge variant="outline" className="mb-4 gap-1 px-3 py-1">
          <Bot className="h-3 w-3" />
          Open Source AI Agent Builder
        </Badge>
        <h1 className="mb-4 text-4xl font-bold tracking-tight sm:text-5xl">
          AI Agent Playground
        </h1>
        <p className="mx-auto max-w-2xl text-lg text-muted-foreground">
          Build, test, and compare AI agents visually. Create sophisticated
          workflows with drag-and-drop, test them in real-time, and share your
          creations with the community.
        </p>
        <div className="mt-6 flex items-center justify-center gap-4">
          <Link href="/builder">
            <Button size="lg" className="gap-2">
              <Plus className="h-4 w-4" />
              Create New Agent
            </Button>
          </Link>
          <Link href="/templates">
            <Button size="lg" variant="outline" className="gap-2">
              Browse Templates
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </div>

      {/* Feature Cards */}
      <div className="grid gap-6 sm:grid-cols-2">
        {features.map((feature) => {
          const Icon = feature.icon;
          return (
            <Link key={feature.href} href={feature.href}>
              <Card className="group h-full transition-all hover:shadow-lg hover:border-violet-500/50">
                <CardHeader>
                  <div
                    className={`mb-3 flex h-12 w-12 items-center justify-center rounded-lg bg-gradient-to-br ${feature.color}`}
                  >
                    <Icon className="h-6 w-6 text-white" />
                  </div>
                  <CardTitle className="group-hover:text-violet-600 dark:group-hover:text-violet-400">
                    {feature.title}
                  </CardTitle>
                  <CardDescription>{feature.description}</CardDescription>
                </CardHeader>
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Supported Providers */}
      <div className="mt-12 rounded-lg border p-6">
        <h2 className="mb-4 text-lg font-semibold">Supported LLM Providers</h2>
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary" className="px-3 py-1">OpenAI (GPT-4o, GPT-4)</Badge>
          <Badge variant="secondary" className="px-3 py-1">Anthropic (Claude 3.5)</Badge>
          <Badge variant="secondary" className="px-3 py-1">Google Gemini</Badge>
          <Badge variant="secondary" className="px-3 py-1">Ollama (Local)</Badge>
        </div>
      </div>
    </div>
  );
}
