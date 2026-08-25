// frontend/app/(workspace)/[workspaceId]/layout.tsx
"use client";
import Link from "next/link";
import { SearchBar } from "@/components/search/search-bar";

export default function WorkspaceIdLayout({ children, params }: { children: React.ReactNode; params: { workspaceId: string } }) {
  return (
    <div>
      <div className="flex items-center gap-4 border-b border-zinc-200 bg-white px-4 py-2 dark:border-zinc-800 dark:bg-zinc-900">
        <SearchBar workspaceId={params.workspaceId} />
        <Link
          href={`/${params.workspaceId}/settings`}
          className="ml-auto rounded-lg px-2 py-1 text-sm text-zinc-600 transition-colors hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
        >
          GitHub Sync →
        </Link>
      </div>
      {children}
    </div>
  );
}
