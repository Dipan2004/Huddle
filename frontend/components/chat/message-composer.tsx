// frontend/components/chat/message-composer.tsx
"use client";
import { useState } from "react";
import { getSocket } from "@/lib/socket-client";
import { Button } from "@/components/ui";

export function MessageComposer({ channelId, onSend }: { channelId: string; onSend?: (content: string) => Promise<unknown> }) {
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const content = text.trim();
    if (!content || sending) return;
    setSending(true);
    setError(null);
    try {
      if (onSend) await onSend(content);
      setText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "failed to send");
    } finally {
      setSending(false);
    }
  }

  return (
    <form onSubmit={submit} className="border-t border-zinc-200 bg-white p-3 dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-end gap-2">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(e); } }}
          placeholder="Message — markdown supported, ``` for code blocks"
          aria-label={`Message channel ${channelId.slice(0, 8)}`}
          className="min-h-[44px] flex-1 resize-none rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
          rows={2}
          maxLength={4000}
        />
        <Button type="submit" loading={sending} disabled={!text.trim()}>Send</Button>
      </div>
      {error && <p role="alert" className="mt-2 text-xs text-red-600 dark:text-red-400">{error}</p>}
    </form>
  );
}
