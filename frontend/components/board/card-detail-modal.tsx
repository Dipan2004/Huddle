// frontend/components/board/card-detail-modal.tsx
"use client";
import { useState } from "react";
import { motion } from "framer-motion";
import { UploadDropzone } from "@/components/files/upload-dropzone";
import { Button, Input, ErrorText } from "@/components/ui";

export function CardDetailModal({
  card,
  members,
  workspaceId,
  onClose,
  onSave,
  onDelete,
}: {
  card: { id: string; title: string; description: string | null; assignee_id: string | null; due_date: string | null; card_key?: string | null };
  members: { user: { id: string; display_name: string } }[];
  workspaceId: string;
  onClose: () => void;
  onSave: (data: { title?: string; description?: string | null; assignee_id?: string | null; due_date?: string | null; card_key?: string | null }) => void;
  onDelete: () => void;
}) {
  const [title, setTitle] = useState(card.title);
  const [description, setDescription] = useState(card.description ?? "");
  const [assignee, setAssignee] = useState(card.assignee_id ?? "");
  const [due, setDue] = useState(card.due_date ?? "");
  const [cardKey, setCardKey] = useState(card.card_key ?? "");
  const [error, setError] = useState<string | null>(null);

  return (
    <motion.div
      className="fixed inset-0 z-50 flex items-center justify-center bg-zinc-950/40 p-4 backdrop-blur-[2px]"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.15 }}
      onClick={onClose}
    >
      <motion.div
        role="dialog"
        aria-modal="true"
        aria-label={`Edit card ${card.title}`}
        className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-xl border border-zinc-200 bg-white p-6 shadow-xl dark:border-zinc-800 dark:bg-zinc-900"
        initial={{ opacity: 0, scale: 0.96, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.96, y: 8 }}
        transition={{ duration: 0.18, ease: "easeOut" }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Edit card</h2>
        <div className="mt-4 space-y-4">
          <Input id="modal-title" label="Title" value={title} onChange={(e) => setTitle(e.target.value)} />

          <div className="space-y-1">
            <label htmlFor="modal-desc" className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">Description</label>
            <textarea
              id="modal-desc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="What needs doing?"
              className="w-full resize-y rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="modal-assignee" className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">Assignee</label>
            <select
              id="modal-assignee"
              value={assignee}
              onChange={(e) => setAssignee(e.target.value)}
              className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
            >
              <option value="">Unassigned</option>
              {members.map((m) => <option key={m.user.id} value={m.user.id}>{m.user.display_name}</option>)}
            </select>
          </div>

          <Input
            id="modal-card-key"
            label="Task ID (for GitHub checkpoint sync)"
            value={cardKey}
            onChange={(e) => setCardKey(e.target.value.toUpperCase())}
            placeholder="e.g. TH-14"
            maxLength={32}
          />
          <p className="-mt-2 text-xs text-zinc-500 dark:text-zinc-500">Commits or branches mentioning this ID auto-move this card.</p>

          <Input id="modal-due" label="Due date" type="date" value={due} onChange={(e) => setDue(e.target.value)} />

          <div className="border-t border-zinc-200 pt-3 dark:border-zinc-800">
            <h3 className="mb-2 text-sm font-medium text-zinc-700 dark:text-zinc-300">Attachments</h3>
            <UploadDropzone workspaceId={workspaceId} cardId={card.id} />
          </div>

          <ErrorText>{error}</ErrorText>

          <div className="flex items-center justify-between pt-1">
            <Button variant="danger" onClick={() => { onDelete(); onClose(); }}>Delete</Button>
            <div className="flex gap-2">
              <Button variant="secondary" onClick={onClose}>Cancel</Button>
              <Button
                onClick={() => {
                  if (!title.trim()) { setError("Title can't be empty"); return; }
                  onSave({
                    title: title.trim(),
                    description: description || null,
                    assignee_id: assignee || null,
                    due_date: due || null,
                    card_key: cardKey.trim() || null,
                  });
                  onClose();
                }}
              >
                Save changes
              </Button>
            </div>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
