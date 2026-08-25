// frontend/app/page.tsx
import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-900 dark:text-zinc-50">Huddle</h1>
      <p className="mt-2 text-zinc-600 dark:text-zinc-400">Spin up a workspace in under 2 minutes — chat, tasks, files in one place.</p>
      <div className="mt-6 flex gap-3">
        <Link href="/login" className="rounded-lg bg-blue-600 px-4 py-2 text-white transition-colors hover:bg-blue-700">Get started</Link>
      </div>
    </main>
  );
}
