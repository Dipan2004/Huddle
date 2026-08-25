// frontend/components/board/card.tsx
"use client";
import { Badge } from "@/components/ui";

export function CardView({
  card,
  dragging,
  onClick,
  onDragStart,
  onDragEnd,
}: {
  card: { id: string; title: string; assignee_id: string | null; due_date: string | null; card_key?: string | null };
  dragging: boolean;
  onClick: () => void;
  onDragStart: (e: React.DragEvent) => void;
  onDragEnd: () => void;
}) {
  const overdue = card.due_date ? new Date(card.due_date) < new Date() : false;
  return (
    <div
      draggable
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onClick(); } }}
      aria-label={`Card: ${card.title}`}
      className={`group cursor-grab rounded-lg border border-zinc-200 bg-white p-3 shadow-sm transition-all duration-150 hover:border-blue-300 hover:shadow-md focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-500 active:cursor-grabbing dark:border-zinc-700 dark:bg-zinc-900 dark:hover:border-blue-700 ${
        dragging ? "opacity-40 ring-2 ring-blue-400" : ""
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm font-medium leading-snug text-zinc-900 dark:text-zinc-100">{card.title}</p>
        {card.card_key && <Badge tone="neutral">{card.card_key}</Badge>}
      </div>
      {(card.assignee_id || card.due_date) && (
        <footer className="mt-2 flex items-center gap-2 text-xs text-zinc-500 dark:text-zinc-400">
          {card.due_date && (
            <span className={overdue ? "font-medium text-red-600 dark:text-red-400" : ""}>
              due {new Date(card.due_date).toLocaleDateString()}
            </span>
          )}
          {card.assignee_id && <span aria-label="assigned">👤 {card.assignee_id.slice(0, 6)}</span>}
        </footer>
      )}
    </div>
  );
}
