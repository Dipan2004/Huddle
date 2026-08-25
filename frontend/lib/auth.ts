// frontend/lib/auth.ts
import { apiFetch } from "./api-client";

export function getOAuthUrl(provider: "google" | "github") {
  return `http://localhost:8000/api/v1/auth/oauth/${provider}/authorize`;
}

export async function register(email: string, password: string, displayName: string) {
  return apiFetch("/api/v1/auth/register", { method: "POST", body: JSON.stringify({ email, password, display_name: displayName }) });
}

export async function login(email: string, password: string) {
  return apiFetch("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
}

export async function consumeInvite(token: string, displayName?: string) {
  return apiFetch("/api/v1/auth/magic-link/consume", { method: "POST", body: JSON.stringify({ token, display_name: displayName }) });
}
