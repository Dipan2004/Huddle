// frontend/app/(workspace)/[workspaceId]/dm/[dmId]/page.tsx
"use client";
import { MessageList } from "@/components/chat/message-list";
import { MessageComposer } from "@/components/chat/message-composer";
import { TypingIndicator } from "@/components/chat/typing-indicator";
import { useMessages } from "@/hooks/use-messages";
import { Badge } from "@/components/ui";

export default function DMPage({ params }: { params: { workspaceId: string; dmId: string } }) {
  const { messages, hasMore, loadMore, send } = useMessages(params.workspaceId, params.dmId);
  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center gap-2 border-b border-zinc-200 bg-white px-4 py-2.5 dark:border-zinc-800 dark:bg-zinc-900">
        <h1 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{params.dmId.slice(0, 8)}</h1>
        <Badge>direct message</Badge>
      </header>
      <div className="flex-1 overflow-y-auto">
        <MessageList messages={messages} hasMore={hasMore} onLoadMore={loadMore} />
      </div>
      <TypingIndicator channelId={params.dmId} />
      <MessageComposer channelId={params.dmId} onSend={send as never} />
    </div>
  );
}
