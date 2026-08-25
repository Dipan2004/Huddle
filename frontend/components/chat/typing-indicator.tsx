// frontend/components/chat/typing-indicator.tsx
"use client";
import { useEffect, useState } from "react";
import { getSocket } from "@/lib/socket-client";

export function TypingIndicator({ channelId }: { channelId: string }) {
  const [typingUsers, setTypingUsers] = useState<Set<string>>(new Set());

  useEffect(() => {
    const s = getSocket();
    const handler = (data: { channel_id: string; user_id: string; typing: boolean }) => {
      if (data.channel_id !== channelId) return;
      setTypingUsers((prev) => {
        const next = new Set(prev);
        if (data.typing) next.add(data.user_id);
        else next.delete(data.user_id);
        return next;
      });
      if (data.typing) setTimeout(() => setTypingUsers((p) => { const n = new Set(p); n.delete(data.user_id); return n; }), 3000);
    };
    s.on("typing", handler as never);
    return () => { s.off("typing", handler as never); };
  }, [channelId]);

  if (typingUsers.size === 0) return <div className="h-6" aria-hidden />;
  return (
    <div className="flex h-6 items-center gap-1.5 px-4" role="status" aria-live="polite">
      <span className="flex gap-0.5">
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-zinc-400 [animation-delay:0ms]" />
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-zinc-400 [animation-delay:150ms]" />
        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-zinc-400 [animation-delay:300ms]" />
      </span>
      <span className="text-xs text-zinc-500">{typingUsers.size === 1 ? "Someone is typing…" : `${typingUsers.size} people typing…`}</span>
    </div>
  );
}
