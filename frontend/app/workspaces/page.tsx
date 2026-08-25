// frontend/app/workspaces/page.tsx
"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button, Card, EmptyState, ErrorText, Input, Skeleton, Badge } from "@/components/ui";
import { useWorkspaces, invalidateWorkspaces } from "@/hooks/use-workspaces";

export default function WorkspacesPage() {
  const router = useRouter();
  const memberships = useWorkspaces();
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  async function createWorkspace(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const res = await fetch("http://localhost:8000/api/v1/workspaces", {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      if (!res.ok) {
        const b = await res.json().catch(() => ({}));
        throw new Error(b.detail ?? "failed to create workspace");
      }
      invalidateWorkspaces();
      const ws = await res.json();
      router.push(`/${ws.id}/board`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "failed to create workspace");
      setCreating(false);
    }
  }

  return (
    <main className="mx-auto max-w-xl px-6 py-12">
      <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Your workspaces</h1>
      <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">Pick a workspace to jump back in.</p>

      <div className="mt-6 space-y-2">
        {memberships === null && (
          <>
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
          </>
        )}
        {memberships?.map((m) => (
          <Link key={m.workspace.id} href={`/${m.workspace.id}/board`} className="block">
            <Card className="flex items-center justify-between px-4 py-3 transition-shadow duration-150 hover:shadow-md">
              <span className="font-medium text-zinc-900 dark:text-zinc-100">{m.workspace.name}</span>
              <Badge tone={m.role === "owner" ? "accent" : "neutral"}>{m.role}</Badge>
            </Card>
          </Link>
        ))}
        {memberships?.length === 0 && (
          <Card><EmptyState icon="🚀" title="No workspaces yet" hint="Create your first one below — it takes seconds." /></Card>
        )}
      </div>

      <form onSubmit={createWorkspace} className="mt-8 flex items-end gap-2">
        <div className="flex-1">
          <Input id="new-ws" label="New workspace" value={name} onChange={(e) => setName(e.target.value)} placeholder="Hackathon squad" required />
        </div>
        <Button type="submit" loading={creating}>Create</Button>
      </form>
      <div className="mt-3"><ErrorText>{error}</ErrorText></div>
    </main>
  );
}
