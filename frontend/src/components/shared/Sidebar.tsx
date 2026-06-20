"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Workflow,
  MessageSquare,
  GitCompare,
  FileJson,
  BookOpen,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Logo } from "@/components/shared/Logo";
import { ThemeToggle } from "@/components/shared/ThemeToggle";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/builder", label: "Builder", icon: Workflow },
  { href: "/playground", label: "Playground", icon: MessageSquare },
  { href: "/compare", label: "Compare", icon: GitCompare },
  { href: "/templates", label: "Templates", icon: FileJson },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-full w-64 flex-col border-r bg-background">
      {/* Header */}
      <div className="flex h-16 items-center justify-between border-b px-4">
        <Logo />
        <ThemeToggle />
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 py-4">
        <nav className="flex flex-col gap-1 px-2">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link key={item.href} href={item.href}>
                <Button
                  variant={isActive ? "secondary" : "ghost"}
                  className={cn(
                    "w-full justify-start gap-3 font-normal",
                    isActive && "bg-violet-500/10 text-violet-600 dark:text-violet-400"
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </Button>
              </Link>
            );
          })}
        </nav>
      </ScrollArea>

      {/* Footer */}
      <div className="border-t p-4">
        <Link
          href="https://github.com/thejenilsoni/ai-agent-playground"
          target="_blank"
          rel="noopener noreferrer"
        >
          <Button variant="outline" className="w-full gap-2" size="sm">
            <BookOpen className="h-4 w-4" />
            Documentation
          </Button>
        </Link>
      </div>
    </aside>
  );
}
