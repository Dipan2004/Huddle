// frontend/components/search/search-bar.tsx
"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";

type Msg = { id: string; content: string; channel_id: string; created_at: string };
type CardHit = { id: string; title: string; board_id: string };
type Results = { query: string; messages: Msg[]; cards: CardHit[] };

export function SearchBar({ workspaceId }: { workspaceId: string }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Results | null>(null);
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!q.trim()) { setResults(null); return; }
    const t = setTimeout(async () => {
      const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/search?q=${encodeURIComponent(q)}`, { credentials: "include" });
      if (res.ok) setResults(await res.json());
    }, 250);
    return () => clearTimeout(t);
  }, [q, workspaceId]);

  useEffect(() => {
    const close = (e: MouseEvent) => { if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const hasHits = results && (results.messages.length > 0 || results.cards.length > 0);

  return (
    <div ref={boxRef} className="relative w-full max-w-md">
      <input
        value={q}
        onFocus={() => setOpen(true)}
        onChange={(e) => { setQ(e.target.value); setOpen(true); }}
        placeholder="Search messages and tasks…"
        aria-label="Search messages and tasks"
        className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
      />
      {open && q.trim() && !results && (
        <div className="absolute z-40 mt-1 w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-500 shadow-lg dark:border-zinc-800 dark:bg-zinc-900">Searching…</div>
      )}
      {open && hasHits && results && (
        <div className="absolute z-40 mt-1 max-h-96 w-full overflow-y-auto rounded-lg border border-zinc-200 bg-white py-1 shadow-lg dark:border-zinc-800 dark:bg-zinc-900">
          {results.cards.map((c) => (
            <Link key={c.id} href={`/${workspaceId}/board`} onClick={() => setOpen(false)} className="flex items-center gap-2 px-3 py-1.5 text-sm hover:bg-zinc-50 dark:hover:bg-zinc-800">
              <span className="rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400">card</span>
              <span className="truncate text-zinc-800 dark:text-zinc-200">{c.title}</span>
            </Link>
          ))}
          {results.messages.map((m) => (
            <Link key={m.id} href={`/${workspaceId}/channel/${m.channel_id}`} onClick={() => setOpen(false)} className="flex items-start gap-2 px-3 py-1.5 text-sm hover:bg-zinc-50 dark:hover:bg-zinc-800">
              <span className="mt-0.5 shrink-0 rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400">msg</span>
              <span className="line-clamp-1 text-zinc-700 dark:text-zinc-300">{m.content.slice(0, 120)}</span>
            </Link>
          ))}
        </div>
      )}
      {open && results && q.trim() && !hasHits && (
        <div className="absolute z-40 mt-1 w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-500 shadow-lg dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-400">
          No results for “{q}”
        </div>
      )}
    </div>
  );
}
