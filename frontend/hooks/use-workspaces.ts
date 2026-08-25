// frontend/hooks/use-workspaces.ts
"use client";
import { useEffect, useState } from "react";

export type Membership = { workspace: { id: string; name: string; slug: string }; role: string };

const TTL_MS = 15_000;
let cache: Membership[] | null = null;
let cachedAt = 0;
let inflight: Promise<Membership[]> | null = null;

/**
 * Shared fetcher for GET /api/v1/workspaces.
 * Deduplicates concurrent callers onto one network request and serves a
 * short-TTL cache afterwards, so the sidebar and any page can both mount
 * without hammering the endpoint (React StrictMode double-effects included).
 */
export async function fetchWorkspaces(force = false): Promise<Membership[]> {
  if (!force && cache && Date.now() - cachedAt < TTL_MS) return cache;
  if (!force && inflight) return inflight;
  inflight = fetch("http://localhost:8000/api/v1/workspaces", { credentials: "include" })
    .then((r) => (r.ok ? r.json() : []))
    .then((m: Membership[]) => {
      cache = m;
      cachedAt = Date.now();
      return m;
    })
    .finally(() => {
      inflight = null;
    });
  return inflight;
}

export function invalidateWorkspaces() {
  cache = null;
  cachedAt = 0;
}

export function useWorkspaces(): Membership[] | null {
  const [memberships, setMemberships] = useState<Membership[] | null>(cache);
  useEffect(() => {
    let alive = true;
    fetchWorkspaces()
      .then((m) => {
        if (alive) setMemberships(m);
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, []);
  return memberships;
}
