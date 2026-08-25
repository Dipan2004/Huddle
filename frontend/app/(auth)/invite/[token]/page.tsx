// frontend/app/(auth)/invite/[token]/page.tsx
"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button, Card, ErrorText, Input } from "@/components/ui";

export default function InvitePage({ params }: { params: { token: string } }) {
  const router = useRouter();
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function accept() {
    setError(null);
    setPending(true);
    try {
      const res = await fetch("http://localhost:8000/api/v1/auth/magic-link/consume", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: params.token, display_name: displayName || undefined }),
      });
      if (!res.ok) {
        const b = await res.json().catch(() => ({}));
        throw new Error(b.detail ?? "link invalid or expired");
      }
      const data = await res.json();
      router.push(data.workspace_id ? `/${data.workspace_id}/board` : "/workspaces");
    } catch (err) {
      setError(err instanceof Error ? err.message : "link invalid or expired");
      setPending(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-zinc-50 px-6 dark:bg-zinc-950">
      <Card className="w-full max-w-sm p-8">
        <h1 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Join your team</h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">You&apos;ve been invited to a Huddle workspace.</p>
        <div className="mt-6 space-y-4">
          <Input id="invite-name" label="Display name" value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="How teammates will see you" />
          <ErrorText>{error}</ErrorText>
          <Button onClick={accept} loading={pending} className="w-full">Accept invite</Button>
        </div>
      </Card>
    </main>
  );
}
