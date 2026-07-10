"use client";

import Link from "next/link";
import { useEffect } from "react";

export default function Error({
  error,
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <section className="mx-auto max-w-2xl">
      <div className="rounded-3xl border border-red-900/20 bg-red-50 p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-clay">Something went wrong</p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">We could not load this page</h1>
        <p className="mt-4 text-sm leading-6 text-ink/75">
          The request failed or the analysis is not ready yet. Try again, or start a new recording.
        </p>
        {error.message ? (
          <p className="mt-3 break-words rounded-2xl bg-white/70 px-4 py-3 font-mono text-xs text-ink/70">
            {error.message}
          </p>
        ) : null}
        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={reset}
            className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85"
          >
            Try again
          </button>
          <Link
            href="/new"
            className="rounded-full border border-ink/20 px-5 py-3 text-sm font-semibold transition hover:border-ink/50"
          >
            Start a new recording
          </Link>
        </div>
      </div>
    </section>
  );
}
