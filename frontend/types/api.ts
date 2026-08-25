// frontend/types/api.ts
export type User = { id: string; email: string; display_name: string };
export type Workspace = { id: string; name: string; slug: string };
export type Membership = { workspace: Workspace; role: string };
