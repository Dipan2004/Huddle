// frontend/components/chat/message-list.tsx
"use client";
import { Message } from "@/hooks/use-messages";
import { EmptyState, Button } from "@/components/ui";

function renderMarkdown(text: string) {
  const esc = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const codeBlock = esc.replace(
    /```(\w*)\n?([\s\S]*?)\n?```/g,
    (_m, lang, code) =>
      `<pre class="my-1 overflow-x-auto rounded-lg bg-zinc-900 p-3 text-[13px] leading-relaxed text-zinc-100"><code class="language-${lang}">${code}</code></pre>`,
  );
  const inline = codeBlock.replace(/`([^`]+)`/g, '<code class="rounded bg-zinc-100 px-1 py-0.5 font-mono text-[13px] text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200">$1</code>');
  return inline.replace(/\n/g, "<br>");
}

export function MessageList({ messages, hasMore, loadingMore, onLoadMore }: { messages: Message[]; hasMore: boolean; loadingMore?: boolean; onLoadMore: () => void }) {
  return (
    <div className="flex flex-col gap-3 overflow-y-auto p-4" role="log" aria-label="Messages">
      {hasMore && (
        <Button variant="ghost" onClick={onLoadMore} className="mx-auto" disabled={loadingMore}>
          {loadingMore ? "Loading…" : "Load earlier messages"}
        </Button>
      )}
      {messages.map((m) => (
        <article key={m.id} className="message-enter max-w-2xl rounded-xl border border-zinc-200 bg-white p-3 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
          <header className="flex items-baseline gap-2">
            <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{m.user_id.slice(0, 8)}</span>
            <time className="text-xs text-zinc-400">{new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time>
          </header>
          <div
            className="mt-1 text-sm leading-relaxed text-zinc-700 dark:text-zinc-300"
            dangerouslySetInnerHTML={{ __html: renderMarkdown(m.content) }}
          />
        </article>
      ))}
      {messages.length === 0 && (
        <EmptyState icon="💬" title="No messages yet" hint="Say hello — this is the start of the channel." />
      )}
    </div>
  );
}
