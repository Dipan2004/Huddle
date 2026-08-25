// frontend/hooks/use-channels.ts
"use client";
import { useCallback, useEffect, useState } from "react";

export type Channel = {
  id: string;
  workspace_id: string;
  name: string;
  is_private: boolean;
  is_dm: boolean;
  dm_key: string | null;
};

const API = "http://localhost:8000/api/v1";

export function useChannels(workspaceId: string | undefined) {
  const [channels, setChannels] = useState<Channel[] | null>(null);
  const [dms, setDms] = useState<Channel[] | null>(null);

  const load = useCallback(async () => {
    if (!workspaceId || !/^[0-9a-f]{8}-/i.test(workspaceId)) {
      setChannels([]);
      setDms([]);
      return;
    }
    const [cRes, dRes] = await Promise.all([
      fetch(`${API}/workspaces/${workspaceId}/channels`, { credentials: "include" }),
      fetch(`${API}/workspaces/${workspaceId}/dms`, { credentials: "include" }),
    ]);
    setChannels(cRes.ok ? await cRes.json() : []);
    setDms(dRes.ok ? await dRes.json() : []);
  }, [workspaceId]);

  useEffect(() => {
    setChannels(null);
    setDms(null);
    load();
  }, [load]);

  const createChannel = useCallback(
    async (name: string): Promise<boolean> => {
      if (!workspaceId) return false;
      const res = await fetch(`${API}/workspaces/${workspaceId}/channels`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, is_private: false }),
      });
      if (!res.ok) return false;
      await load();
      return true;
    },
    [workspaceId, load],
  );

  return { channels, dms, reload: load, createChannel };
}
