// frontend/app/(workspace)/[workspaceId]/channel/[channelId]/page.tsx
"use client";
import { useEffect, useState } from "react";
import { MessageList } from "@/components/chat/message-list";
import { MessageComposer } from "@/components/chat/message-composer";
import { TypingIndicator } from "@/components/chat/typing-indicator";
import { UploadDropzone } from "@/components/files/upload-dropzone";
import { useMessages } from "@/hooks/use-messages";

export default function ChannelPage({ params }: { params: { workspaceId: string; channelId: string } }) {
  const { messages, hasMore, loadMore, send } = useMessages(params.workspaceId, params.channelId);
  const [name, setName] = useState<string | null>(null);
  const [filesOpen, setFilesOpen] = useState(false);

  useEffect(() => {
    fetch(`http://localhost:8000/api/v1/workspaces/${params.workspaceId}/channels/${params.channelId}`, { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((c) => setName(c?.name ?? null))
      .catch(() => {});
  }, [params.workspaceId, params.channelId]);

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-zinc-200 bg-white px-4 py-2.5 dark:border-zinc-800 dark:bg-zinc-900">
        <h1 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
          <span className="text-zinc-400">#</span> {name ?? params.channelId.slice(0, 8)}
        </h1>
        <button
          onClick={() => setFilesOpen((v) => !v)}
          aria-expanded={filesOpen}
          className="rounded-lg px-2 py-1 text-xs font-medium text-zinc-600 transition-colors hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
        >
          {filesOpen ? "Hide files" : "Files"}
        </button>
      </header>
      <div className="flex-1 overflow-y-auto">
        <MessageList messages={messages} hasMore={hasMore} onLoadMore={loadMore} />
      </div>
      <TypingIndicator channelId={params.channelId} />
      <MessageComposer channelId={params.channelId} onSend={send as never} />
      {filesOpen && (
        <div className="border-t border-zinc-200 bg-zinc-50 p-3 dark:border-zinc-800 dark:bg-zinc-950">
          <UploadDropzone workspaceId={params.workspaceId} channelId={params.channelId} />
        </div>
      )}
    </div>
  );
}
