// frontend/app/(workspace)/[workspaceId]/board/page.tsx
import { redirect } from "next/navigation";
import { KanbanBoard } from "@/components/board/kanban-board";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export default function BoardPage({ params }: { params: { workspaceId: string } }) {
  // Guard: stray navigations like /workspaces/board land here with a non-UUID
  // segment and would spam the API with malformed calls. Bounce to the list.
  if (!UUID_RE.test(params.workspaceId)) redirect("/workspaces");
  return <KanbanBoard workspaceId={params.workspaceId} />;
}
