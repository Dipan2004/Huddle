// frontend/hooks/use-socket-events.ts
"use client";
import { useEffect } from "react";
import { getSocket } from "@/lib/socket-client";

export function useSocketEvents(events: Record<string, (data: unknown) => void>) {
  useEffect(() => {
    const s = getSocket();
    for (const [ev, handler] of Object.entries(events)) s.on(ev, handler as never);
    return () => {
      for (const [ev, handler] of Object.entries(events)) s.off(ev, handler as never);
    };
  }, [events]);
}

export function useTyping(channelId: string, onTyping: (data: { user_id: string; typing: boolean }) => void) {
  useEffect(() => {
    const s = getSocket();
    const h = (data: { channel_id: string; user_id: string; typing: boolean }) => {
      if (data.channel_id === channelId) onTyping(data);
    };
    s.on("typing", h as never);
    return () => { s.off("typing", h as never); };
  }, [channelId, onTyping]);
}
