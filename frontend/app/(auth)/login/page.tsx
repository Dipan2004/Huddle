// frontend/app/(auth)/login/page.tsx
"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button, Card, ErrorText, Input } from "@/components/ui";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      const endpoint = mode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const body = mode === "register"
        ? JSON.stringify({ email, password, display_name: displayName })
        : JSON.stringify({ email, password });
      const res = await fetch(`http://localhost:8000${endpoint}`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json" }, body,
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(typeof data.detail === "string" ? data.detail : `${mode} failed`);
      }
      router.push("/workspaces");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-zinc-50 px-6 dark:bg-zinc-950">
      <Card className="w-full max-w-sm p-8">
        <div className="mb-6">
          <h1 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Huddle</h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            {mode === "login" ? "Sign in to your workspace" : "Create your account"}
          </p>
        </div>

        <form onSubmit={onSubmit} className="space-y-4">
          <Input id="email" label="Email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@team.com" required />
          <Input id="password" label="Password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" required minLength={8} />
          {mode === "register" && (
            <Input id="displayName" label="Display name" autoComplete="name" value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Dipan" required />
          )}
          <ErrorText>{error}</ErrorText>
          <Button type="submit" loading={pending} className="w-full">
            {mode === "register" ? "Create account" : "Sign in"}
          </Button>
        </form>

        <button
          onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}
          className="mt-4 w-full text-center text-sm text-blue-600 hover:text-blue-700 hover:underline dark:text-blue-400"
        >
          {mode === "login" ? "Need an account? Sign up" : "Have an account? Sign in"}
        </button>

        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
          <span className="text-xs uppercase tracking-wide text-zinc-400">or</span>
          <span className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <a href="http://localhost:8000/api/v1/auth/oauth/google/authorize"><Button type="button" variant="secondary" className="w-full">Google</Button></a>
          <a href="http://localhost:8000/api/v1/auth/oauth/github/authorize"><Button type="button" variant="secondary" className="w-full">GitHub</Button></a>
        </div>
      </Card>
    </main>
  );
}
