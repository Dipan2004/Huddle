// frontend/components/board/kanban-board.tsx
"use client";
import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CardView } from "./card";
import { CardDetailModal } from "./card-detail-modal";
import { useBoard } from "@/hooks/use-board";
import { Button, Skeleton, Input } from "@/components/ui";

const columnTints: Record<string, string> = {
  Backlog: "bg-zinc-100 dark:bg-zinc-800/60",
  "In Progress": "bg-blue-50 dark:bg-blue-950/30",
  Done: "bg-green-50 dark:bg-green-950/30",
};

export function KanbanBoard({ workspaceId }: { workspaceId: string }) {
  const { board, members, createCard, updateCard, deleteCard, moveCard } = useBoard(workspaceId);
  const [newTitle, setNewTitle] = useState<Record<string, string>>({});
  const [selected, setSelected] = useState<string | null>(null);
  const [dragId, setDragId] = useState<string | null>(null);
  const [dragOverCol, setDragOverCol] = useState<string | null>(null);

  if (!board) {
    return (
      <div className="flex gap-4 p-4">
        {[0, 1, 2].map((i) => (
          <div key={i} className="w-72 shrink-0 space-y-2 rounded-xl bg-zinc-100 p-3 dark:bg-zinc-800/60">
            <Skeleton className="h-5 w-24" />
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-20 w-full" />
          </div>
        ))}
      </div>
    );
  }

  const selectedCard = board.cards.find((c) => c.id === selected) ?? null;

  const onDrop = (colId: string, idx: number) => {
    setDragOverCol(null);
    if (!dragId) return;
    moveCard(dragId, colId, idx);
    setDragId(null);
  };

  return (
    <div className="flex h-full gap-4 overflow-x-auto p-4">
      {board.columns.sort((a, b) => a.position - b.position).map((col) => {
        const colCards = board.cards.filter((c) => c.column_id === col.id).sort((a, b) => a.position - b.position);
        const isDropTarget = dragOverCol === col.id && dragId !== null;
        return (
          <section
            key={col.id}
            aria-label={`${col.name} column`}
            onDragOver={(e) => { e.preventDefault(); setDragOverCol(col.id); }}
            onDragLeave={() => setDragOverCol((cur) => (cur === col.id ? null : cur))}
            onDrop={() => onDrop(col.id, colCards.length)}
            className={`flex w-72 shrink-0 flex-col rounded-xl border p-2 transition-colors duration-150 ${
              isDropTarget
                ? "border-blue-400 bg-blue-50/80 ring-2 ring-blue-400/30 dark:border-blue-600 dark:bg-blue-950/40"
                : `${columnTints[col.name] ?? "bg-zinc-100 dark:bg-zinc-800/60"} border-transparent`
            }`}
          >
            <header className="flex items-center justify-between px-1 py-1">
              <h2 className="text-sm font-semibold text-zinc-700 dark:text-zinc-300">{col.name}</h2>
              <span className="rounded-full bg-white/70 px-2 text-xs font-medium text-zinc-500 dark:bg-zinc-900/70 dark:text-zinc-400">{colCards.length}</span>
            </header>

            <div className="mt-2 flex min-h-[80px] flex-col gap-2">
              <AnimatePresence initial={false}>
                {colCards.map((card, idx) => (
                  <motion.div
                    key={card.id}
                    layout
                    layoutId={card.id}
                    transition={{ type: "spring", stiffness: 500, damping: 35 }}
                    initial={{ opacity: 0, scale: 0.96 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.96 }}
                    onDragOver={(e) => { e.preventDefault(); e.stopPropagation(); }}
                    onDrop={(e) => { e.stopPropagation(); onDrop(col.id, idx); }}
                  >
                    <CardView
                      card={card}
                      dragging={dragId === card.id}
                      onClick={() => setSelected(card.id)}
                      onDragStart={(e) => { setDragId(card.id); e.dataTransfer.effectAllowed = "move"; }}
                      onDragEnd={() => { setDragId(null); setDragOverCol(null); }}
                    />
                  </motion.div>
                ))}
              </AnimatePresence>
              {colCards.length === 0 && (
                <div className={`rounded-lg border-2 border-dashed p-4 text-center text-xs transition-colors ${isDropTarget ? "border-blue-400 text-blue-600" : "border-zinc-300 text-zinc-400 dark:border-zinc-700"}`}>
                  {isDropTarget ? "Release to drop here" : "No cards"}
                </div>
              )}
            </div>

            <form
              className="mt-3 flex gap-1"
              onSubmit={(e) => { e.preventDefault(); const t = (newTitle[col.id] ?? "").trim(); if (t) { createCard(col.id, t); setNewTitle((p) => ({ ...p, [col.id]: "" })); } }}
            >
              <Input
                id={`new-card-${col.id}`}
                label=""
                value={newTitle[col.id] ?? ""}
                onChange={(e) => setNewTitle((p) => ({ ...p, [col.id]: e.target.value }))}
                placeholder="New card title"
                aria-label={`New card in ${col.name}`}
                className="!py-1.5"
              />
              <Button type="submit" variant="secondary" className="shrink-0 !px-3">Add</Button>
            </form>
          </section>
        );
      })}

      <AnimatePresence>
        {selectedCard && (
          <CardDetailModal
            card={selectedCard}
            members={members}
            workspaceId={workspaceId}
            onClose={() => setSelected(null)}
            onSave={(data) => updateCard(selectedCard.id, data as never)}
            onDelete={() => { deleteCard(selectedCard.id); setSelected(null); }}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
