// frontend/hooks/use-messages.ts
"use client";
import { useCallback, useEffect, useState } from "react";
import { getSocket } from "@/lib/socket-client";

export type Message = { id: string; channel_id: string; user_id: string; content: string; created_at: string };

export function useMessages(workspaceId: string, channelId: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);

  const fetchPage = useCallback(
    async (cursor?: string | null) => {
      setLoading(true);
      const params = new URLSearchParams();
      if (cursor) params.set("cursor", cursor);
      params.set("limit", "20");
      const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/channels/${channelId}/messages?${params}`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        if (cursor) setMessages((prev) => [...data.messages, ...prev]);
        else setMessages(data.messages);
        setNextCursor(data.next_cursor);
        setHasMore(data.has_more);
      }
      setLoading(false);
    },
    [workspaceId, channelId],
  );

  useEffect(() => {
    fetchPage(null);
  }, [fetchPage]);

  useEffect(() => {
    const s = getSocket();
    s.emit("join_channel", { channel_id: channelId, workspace_id: workspaceId });
    const handler = (msg: Message) => {
      if (msg.channel_id === channelId) setMessages((prev) => [...prev, msg]);
    };
    s.on("new_message", handler);
    return () => {
      s.off("new_message", handler);
      s.emit("leave_channel", { channel_id: channelId });
    };
  }, [channelId, workspaceId]);

  const loadMore = () => {
    if (hasMore && nextCursor) fetchPage(nextCursor);
  };

  const send = async (content: string) => {
    const s = getSocket();
    return new Promise((resolve, reject) => {
      s.emit("send_message", { channel_id: channelId, content }, (ack: { ok?: boolean; error?: string; message?: Message }) => {
        if (ack?.error) reject(new Error(ack.error));
        else resolve(ack);
      });
    });
  };

  return { messages, hasMore, loading, loadMore, send, refresh: () => fetchPage(null) };
}
