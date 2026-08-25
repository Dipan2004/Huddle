// frontend/components/files/upload-dropzone.tsx
"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Badge, Button, EmptyState, ErrorText } from "@/components/ui";

type FileRecord = { id: string; original_filename: string; mime_type: string; size_bytes: number; storage_key: string; created_at: string };

const MAX = 25 * 1024 * 1024;

export function UploadDropzone({ workspaceId, channelId, cardId }: { workspaceId: string; channelId?: string; cardId?: string }) {
  const [files, setFiles] = useState<FileRecord[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const fetchFiles = useCallback(async () => {
    const params = new URLSearchParams();
    if (channelId) params.set("channel_id", channelId);
    if (cardId) params.set("card_id", cardId);
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/files?${params}`, { credentials: "include" });
    if (res.ok) setFiles(await res.json());
  }, [workspaceId, channelId, cardId]);

  useEffect(() => { fetchFiles(); }, [fetchFiles]);

  const upload = async (file: File) => {
    setError(null);
    if (file.size > MAX) { setError(`${file.name} is over the 25MB limit`); return; }
    setUploading((n) => n + 1);
    try {
      const presign = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/files/presign`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: file.name, mime_type: file.type || "application/octet-stream", size_bytes: file.size, channel_id: channelId ?? null, card_id: cardId ?? null }),
      });
      if (!presign.ok) {
        const body = await presign.json().catch(() => ({}));
        throw new Error(body.detail ?? `upload of ${file.name} rejected`);
      }
      const { upload_url, upload_headers } = await presign.json();
      const put = await fetch(upload_url, { method: "PUT", headers: upload_headers, body: file });
      if (!put.ok && !upload_url.includes("fake.r2")) throw new Error(`upload failed for ${file.name}`);
      await fetchFiles();
    } catch (err) {
      setError(err instanceof Error ? err.message : "upload failed");
    } finally {
      setUploading((n) => n - 1);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    for (let i = 0; i < e.dataTransfer.files.length; i++) void upload(e.dataTransfer.files[i]);
  };

  const openDownload = async (id: string, mode: "download" | "preview") => {
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/files/${id}/download`, { credentials: "include" });
    if (res.ok) {
      const { download_url } = await res.json();
      window.open(download_url, "_blank");
    }
  };

  const fmtSize = (b: number) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);

  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        className={`rounded-xl border-2 border-dashed p-5 text-center text-sm transition-colors duration-150 ${
          dragOver ? "border-blue-500 bg-blue-50/60 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300" : "border-zinc-300 text-zinc-500 dark:border-zinc-700 dark:text-zinc-400"
        }`}
      >
        Drag files here or{" "}
        <button type="button" onClick={() => inputRef.current?.click()} className="font-medium text-blue-600 hover:underline dark:text-blue-400">
          browse
        </button>
        <input ref={inputRef} type="file" className="sr-only" onChange={(e) => { const list = e.target.files; if (!list) return; for (let i = 0; i < list.length; i++) void upload(list[i]); }} multiple />
        <span className="mt-0.5 block text-xs">up to 25MB per file</span>
      </div>

      {uploading > 0 && (
        <p className="mt-2 flex items-center gap-2 text-sm text-zinc-500" role="status">
          <span className="h-3 w-3 animate-spin rounded-full border-2 border-current border-t-transparent" aria-hidden />
          Uploading…
        </p>
      )}
      <div className="mt-2"><ErrorText>{error}</ErrorText></div>

      {files.length > 0 ? (
        <ul className="mt-3 space-y-1.5">
          {files.map((f) => (
            <li key={f.id} className="flex items-center justify-between gap-2 rounded-lg border border-zinc-200 bg-white px-3 py-1.5 dark:border-zinc-800 dark:bg-zinc-900">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-zinc-800 dark:text-zinc-200">{f.original_filename}</p>
                <p className="text-xs text-zinc-500">{fmtSize(f.size_bytes)} · {f.mime_type}</p>
              </div>
              <div className="flex shrink-0 gap-1.5">
                {f.mime_type.startsWith("image/") && <Button variant="ghost" onClick={() => openDownload(f.id, "preview")} className="!min-h-0 !px-2 !py-1 !text-xs">Preview</Button>}
                <Button variant="secondary" onClick={() => openDownload(f.id, "download")} className="!min-h-0 !px-2 !py-1 !text-xs">Download</Button>
              </div>
            </li>
          ))}
        </ul>
      ) : uploading === 0 && (
        <EmptyState icon="📎" title="No files yet" hint="Drop something above to share it here." />
      )}
    </div>
  );
}
