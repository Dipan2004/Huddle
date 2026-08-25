// frontend/hooks/use-board.ts
"use client";
import { useCallback, useEffect, useState } from "react";

export type Card = { id: string; board_id: string; column_id: string; title: string; description: string | null; assignee_id: string | null; due_date: string | null; position: number; card_key?: string | null; created_at: string };
export type Column = { id: string; name: string; key: string; position: number };
export type BoardDetail = { id: string; workspace_id: string; name: string; columns: Column[]; cards: Card[] };
export type Member = { user: { id: string; email: string; display_name: string }; role: string; user_id: string };

export function useBoard(workspaceId: string) {
  const [board, setBoard] = useState<BoardDetail | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchBoard = useCallback(async () => {
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/boards`, { credentials: "include" });
    if (!res.ok) return;
    const boards = await res.json();
    if (boards.length === 0) return;
    const b = boards[0];
    const detail = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/boards/${b.id}`, { credentials: "include" }).then((r) => r.json());
    setBoard(detail);
    setLoading(false);
  }, [workspaceId]);

  const fetchMembers = useCallback(async () => {
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/members`, { credentials: "include" });
    if (res.ok) setMembers(await res.json());
  }, [workspaceId]);

  useEffect(() => {
    fetchBoard();
    fetchMembers();
  }, [fetchBoard, fetchMembers]);

  const createCard = async (columnId: string, title: string) => {
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/boards/${board!.id}/cards`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title, column_id: columnId }) });
    if (res.ok) await fetchBoard();
  };

  const updateCard = async (cardId: string, data: Partial<Card> & { column_id?: string; position?: number; card_key?: string | null }) => {
    const payload = { ...data };
    if ("card_key" in payload && typeof payload.card_key === "string") {
      payload.card_key = payload.card_key.toUpperCase();
    }
    const res = await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/boards/${board!.id}/cards/${cardId}`, { method: "PATCH", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    if (res.ok) await fetchBoard();
  };

  const deleteCard = async (cardId: string) => {
    await fetch(`http://localhost:8000/api/v1/workspaces/${workspaceId}/boards/${board!.id}/cards/${cardId}`, { method: "DELETE", credentials: "include" });
    await fetchBoard();
  };

  const moveCard = async (cardId: string, columnId: string, position: number) => {
    await updateCard(cardId, { column_id: columnId, position });
  };

  return { board, members, loading, createCard, updateCard, deleteCard, moveCard, refresh: fetchBoard };
}
