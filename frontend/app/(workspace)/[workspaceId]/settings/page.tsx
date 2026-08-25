// frontend/app/(workspace)/[workspaceId]/settings/page.tsx
"use client";
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Card, ErrorText, Input, Skeleton } from "@/components/ui";

type Status = {
  connected: boolean;
  repo_full_name?: string;
  default_branch?: string;
  branches?: { name: string; sha: string; committed_at: string }[];
  progress?: { total: number; done: number; percent: number };
};

export default function SettingsPage({ params }: { params: { workspaceId: string } }) {
  const [status, setStatus] = useState<Status | null>(null);
  const [repo, setRepo] = useState("");
  const [installationId, setInstallationId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  const load = useCallback(async () => {
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${params.workspaceId}/github`, { credentials: "include" });
    if (res.ok) setStatus(await res.json());
  }, [params.workspaceId]);

  useEffect(() => { load(); }, [load]);

  async function connect(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setConnecting(true);
    try {
      const res = await fetch(`http://localhost:8000/api/v1/workspaces/${params.workspaceId}/github/connect`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ installation_id: Number(installationId), repo_full_name: repo, default_branch: "main" }),
      });
      if (!res.ok) { const b = await res.json().catch(() => ({})); throw new Error(b.detail ?? "connect failed"); }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "connect failed");
    } finally {
      setConnecting(false);
    }
  }

  async function uploadPrd() {
    setError(null);
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${params.workspaceId}/github/prd-upload`, {
      method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}),
    });
    if (!res.ok) { const b = await res.json().catch(() => ({})); setError(b.detail ?? "PRD upload failed"); return; }
    await load();
  }

  return (
    <main className="mx-auto max-w-2xl px-6 py-8">
      <h1 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">GitHub Sync</h1>
      <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">Connect a repo to track pushes and sync progress.</p>

      {!status ? (
        <Card className="mt-4 p-4"><Skeleton className="h-32 w-full" /></Card>
      ) : !status.connected ? (
        <Card className="mt-4 p-5">
          <form onSubmit={connect} className="space-y-4">
            <p className="text-sm text-zinc-600 dark:text-zinc-400">
              Install the GitHub App on your repo, then paste the installation ID and repo name here.
            </p>
            <Input id="inst-id" label="Installation ID" value={installationId} onChange={(e) => setInstallationId(e.target.value)} placeholder="e.g. 12345" required />
            <Input id="repo-name" label="Repository" value={repo} onChange={(e) => setRepo(e.target.value)} placeholder="owner/repo" required />
            <ErrorText>{error}</ErrorText>
            <Button type="submit" loading={connecting}>Connect repository</Button>
          </form>
        </Card>
      ) : (
        <div className="mt-4 space-y-4">
          <Card className="p-5">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="font-medium text-zinc-900 dark:text-zinc-100">{status.repo_full_name}</h2>
                <p className="text-xs text-zinc-500">default branch: {status.default_branch}</p>
              </div>
              <Button variant="secondary" onClick={async () => { await fetch(`http://localhost:8000/api/v1/workspaces/${params.workspaceId}/github`, { method: "DELETE", credentials: "include" }); await load(); }}>
                Disconnect
              </Button>
            </div>

            {status.progress && (
              <div className="mt-4">
                <div className="flex items-baseline justify-between text-sm">
                  <span className="font-medium text-zinc-700 dark:text-zinc-300">Progress</span>
                  <Badge tone="success">{status.progress.percent}%</Badge>
                </div>
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800" role="progressbar" aria-valuenow={status.progress.percent} aria-valuemin={0} aria-valuemax={100}>
                  <div className="h-full rounded-full bg-green-500 transition-all duration-300" style={{ width: `${status.progress.percent}%` }} />
                </div>
                <p className="mt-1 text-xs text-zinc-500">{status.progress.done} of {status.progress.total} cards done</p>
              </div>
            )}

            <div className="mt-4 border-t border-zinc-200 pt-3 dark:border-zinc-800">
              <Button variant="secondary" onClick={uploadPrd}>Commit PRD.md → /docs</Button>
            </div>
            <div className="mt-3"><ErrorText>{error}</ErrorText></div>
          </Card>

          <Card className="overflow-hidden">
            <h2 className="border-b border-zinc-200 px-4 py-3 text-xs font-semibold uppercase tracking-wide text-zinc-500 dark:border-zinc-800">Last commit per branch</h2>
            <ul className="divide-y divide-zinc-100 dark:divide-zinc-800">
              {(status.branches ?? []).map((b) => (
                <li key={b.name} className="flex items-center justify-between px-4 py-2.5 text-sm">
                  <span className="flex items-center gap-2 font-medium text-zinc-800 dark:text-zinc-200">
                    {b.name}
                    {b.name === status.default_branch && <Badge tone="accent">default</Badge>}
                  </span>
                  <span className="text-xs text-zinc-500">{b.sha} · {new Date(b.committed_at).toLocaleString()}</span>
                </li>
              ))}
              {(status.branches ?? []).length === 0 && (
                <li className="px-4 py-3 text-sm text-zinc-500">No branches reported yet — push something.</li>
              )}
            </ul>
          </Card>
        </div>
      )}
    </main>
  );
}
