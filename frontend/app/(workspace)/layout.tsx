// frontend/app/(workspace)/layout.tsx
"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useWorkspaces } from "@/hooks/use-workspaces";
import { useChannels } from "@/hooks/use-channels";
import { Badge, Skeleton } from "@/components/ui";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const memberships = useWorkspaces();
  const workspaceId = pathname.split("/")[1] ?? "";
  const activeWorkspace = memberships?.find((m) => m.workspace.id === workspaceId);
  const inWorkspace = /^[0-9a-f]{8}-/i.test(workspaceId);
  const { channels, dms, createChannel } = useChannels(inWorkspace ? workspaceId : undefined);

  const [newChannel, setNewChannel] = useState("");
  const [creating, setCreating] = useState(false);
  const [showInput, setShowInput] = useState(false);

  async function submitChannel(e: React.FormEvent) {
    e.preventDefault();
    const name = newChannel.trim().replace(/^#/, "");
    if (!name) return;
    setCreating(true);
    const ok = await createChannel(name);
    setCreating(false);
    if (ok) {
      setNewChannel("");
      setShowInput(false);
    }
  }

  const channelLink = (base: "channel" | "dm", id: string) => `/${workspaceId}/${base}/${id}`;
  const isActive = (href: string) => pathname === href;

  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 overflow-y-auto border-r border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900">
        <div className="px-4 py-4">
          <Link href="/workspaces" className="text-sm font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Huddle</Link>
        </div>

        <nav className="space-y-1 px-2" aria-label="Workspaces">
          <h2 className="px-2 pb-1 text-xs font-semibold uppercase tracking-wide text-zinc-400">Workspaces</h2>
          {memberships === null && <div className="space-y-1 px-2"><Skeleton className="h-8 w-full" /><Skeleton className="h-8 w-full" /></div>}
          {memberships?.map((m) => {
            const active = m.workspace.id === workspaceId;
            return (
              <Link
                key={m.workspace.id}
                href={`/${m.workspace.id}/board`}
                className={`flex items-center justify-between rounded-lg px-2 py-1.5 text-sm transition-colors duration-150 ${
                  active
                    ? "bg-blue-50 font-medium text-blue-700 dark:bg-blue-950/50 dark:text-blue-300"
                    : "text-zinc-700 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-800"
                }`}
              >
                <span className="truncate">{m.workspace.name}</span>
                {active && <Badge tone="accent">current</Badge>}
              </Link>
            );
          })}
        </nav>

        {inWorkspace && (
          <>
            <nav className="mt-4 space-y-1 px-2" aria-label="Channels">
              <div className="flex items-center justify-between px-2 pb-1">
                <h2 className="text-xs font-semibold uppercase tracking-wide text-zinc-400">Channels</h2>
                <button
                  onClick={() => setShowInput((v) => !v)}
                  aria-label="Create channel"
                  className="rounded px-1 text-sm leading-none text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                >
                  +
                </button>
              </div>
              {channels === null && <div className="space-y-1 px-2"><Skeleton className="h-7 w-full" /></div>}
              {channels?.length === 0 && <p className="px-2 text-xs text-zinc-400">No channels yet</p>}
              {channels?.map((c) => {
                const href = channelLink("channel", c.id);
                return (
                  <Link
                    key={c.id}
                    href={href}
                    aria-current={isActive(href) ? "page" : undefined}
                    className={`block truncate rounded-lg px-2 py-1.5 text-sm transition-colors duration-150 ${
                      isActive(href)
                        ? "bg-blue-50 font-medium text-blue-700 dark:bg-blue-950/50 dark:text-blue-300"
                        : c.is_private
                          ? "text-zinc-500 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
                          : "text-zinc-700 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-800"
                    }`}
                  >
                    {c.is_private ? "🔒" : "#"} {c.name}
                  </Link>
                );
              })}
              {(showInput || channels?.length === 0) && (
                <form onSubmit={submitChannel} className="px-2 pb-1 pt-1">
                  <input
                    value={newChannel}
                    onChange={(e) => setNewChannel(e.target.value)}
                    placeholder="channel-name"
                    aria-label="New channel name"
                    autoFocus={showInput}
                    className="w-full rounded-md border border-zinc-300 bg-white px-2 py-1 text-xs focus:border-blue-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
                  />
                  {creating && <p className="px-0 pt-1 text-[11px] text-zinc-400">Creating…</p>}
                </form>
              )}
            </nav>

            <nav className="mt-4 space-y-1 px-2" aria-label="Direct messages">
              <h2 className="px-2 pb-1 text-xs font-semibold uppercase tracking-wide text-zinc-400">Direct messages</h2>
              {dms === null && <div className="space-y-1 px-2"><Skeleton className="h-7 w-full" /></div>}
              {dms?.length === 0 && (
                <p className="px-2 text-xs leading-relaxed text-zinc-400">
                  None yet — search a teammate&apos;s messages and reply to start one.
                </p>
              )}
              {dms?.map((d) => {
                const href = channelLink("dm", d.id);
                return (
                  <Link
                    key={d.id}
                    href={href}
                    aria-current={isActive(href) ? "page" : undefined}
                    className={`block truncate rounded-lg px-2 py-1.5 text-sm transition-colors duration-150 ${
                      isActive(href)
                        ? "bg-blue-50 font-medium text-blue-700 dark:bg-blue-950/50 dark:text-blue-300"
                        : "text-zinc-600 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
                    }`}
                  >
                    DM · {d.name.replace(/^dm-/, "").slice(0, 8)}
                  </Link>
                );
              })}
            </nav>
          </>
        )}

        <div className="mt-auto border-t border-zinc-200 px-4 py-3 dark:border-zinc-800" style={{ marginTop: "auto" }}>
          {inWorkspace && activeWorkspace && (
            <Link
              href={`/${workspaceId}/settings`}
              className={`mb-1 block truncate rounded-lg px-0 py-1 text-xs transition-colors ${
                isActive(`/${workspaceId}/settings`)
                  ? "font-medium text-blue-700 dark:text-blue-300"
                  : "text-zinc-500 hover:text-zinc-700 hover:underline dark:text-zinc-400 dark:hover:text-zinc-200"
              }`}
            >
              GitHub Sync →
            </Link>
          )}
          <Link href="/workspaces" className="text-xs text-zinc-500 hover:text-zinc-700 hover:underline dark:text-zinc-400 dark:hover:text-zinc-200">
            All workspaces →
          </Link>
        </div>
      </aside>
      <main className="min-w-0 flex-1">{children}</main>
    </div>
  );
}
