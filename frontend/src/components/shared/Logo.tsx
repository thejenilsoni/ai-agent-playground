import { Bot } from "lucide-react";
import Link from "next/link";

export function Logo({ className = "" }: { className?: string }) {
  return (
    <Link href="/" className={`flex items-center gap-2 ${className}`}>
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600">
        <Bot className="h-5 w-5 text-white" />
      </div>
      <span className="text-lg font-bold tracking-tight">
        Agent<span className="text-violet-500">Playground</span>
      </span>
    </Link>
  );
}
