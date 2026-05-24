"use client";

import { FormEvent, useState, useTransition } from "react";

import {
  CompareSessionsResponse,
  MeasurementName,
  compareFitSessions
} from "@/lib/api";

const measurements: Array<{ key: MeasurementName; label: string }> = [
  { key: "kneeAngleBottom", label: "Knee angle at bottom" },
  { key: "hipAngleTop", label: "Hip angle at top" },
  { key: "torsoAngle", label: "Torso angle" },
  { key: "shoulderAngle", label: "Shoulder angle" },
  { key: "elbowAngle", label: "Elbow angle" }
];

export default function ComparePage() {
  const [beforeFitId, setBeforeFitId] = useState("");
  const [afterFitId, setAfterFitId] = useState("");
  const [comparison, setComparison] = useState<CompareSessionsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const before = beforeFitId.trim();
    const after = afterFitId.trim();
    if (!before || !after) {
      setError("Enter both fit IDs before comparing.");
      return;
    }

    setError(null);
    startTransition(async () => {
      try {
        setComparison(await compareFitSessions(before, after));
      } catch (caughtError) {
        setComparison(null);
        setError(caughtError instanceof Error ? caughtError.message : "Failed to compare fits.");
      }
    });
  }

  return (
    <section className="max-w-5xl">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-clay">Compare</p>
      <h1 className="mt-3 text-3xl font-bold tracking-tight">Before and after comparison</h1>
      <p className="mt-4 max-w-3xl text-ink/75">
        Enter two completed fit session IDs to compare shared angle measurements. Keep this simple
        for the MVP: before, after, and degree change.
      </p>

      <form
        onSubmit={handleSubmit}
        className="mt-8 grid gap-4 rounded-3xl border border-ink/10 bg-paper/80 p-5 md:grid-cols-[1fr_1fr_auto]"
      >
        <label className="block">
          <span className="text-sm font-semibold">Before fit ID</span>
          <input
            value={beforeFitId}
            onChange={(event) => setBeforeFitId(event.target.value)}
            placeholder="fit_..."
            className="mt-2 w-full rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 text-sm outline-none focus:border-clay"
          />
        </label>
        <label className="block">
          <span className="text-sm font-semibold">After fit ID</span>
          <input
            value={afterFitId}
            onChange={(event) => setAfterFitId(event.target.value)}
            placeholder="fit_..."
            className="mt-2 w-full rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 text-sm outline-none focus:border-clay"
          />
        </label>
        <button
          type="submit"
          disabled={isPending}
          className="self-end rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isPending ? "Comparing..." : "Compare"}
        </button>
      </form>

      {error ? (
        <p className="mt-6 rounded-2xl border border-red-900/20 bg-red-50 px-4 py-3 text-sm text-red-900">
          {error}
        </p>
      ) : null}

      {comparison ? (
        <section className="mt-8">
          <div className="rounded-3xl border border-ink/10 bg-paper/85 p-5">
            <p className="text-sm text-ink/60">
              <span className="font-mono">{comparison.beforeFitId}</span> to{" "}
              <span className="font-mono">{comparison.afterFitId}</span>
            </p>
            <h2 className="mt-3 text-xl font-bold">Comparison summary</h2>
            <p className="mt-2 text-ink/75">{comparison.summary}</p>
          </div>

          <div className="mt-5 overflow-hidden rounded-3xl border border-ink/10 bg-paper/80">
            <div className="grid grid-cols-[1.3fr_1fr_1fr_1fr] gap-3 border-b border-ink/10 bg-white/40 px-4 py-3 text-sm font-semibold">
              <span>Measurement</span>
              <span>Before</span>
              <span>After</span>
              <span>Change</span>
            </div>
            {measurements.map((measurement) => {
              const difference = comparison.differences[measurement.key];
              if (!difference) {
                return null;
              }

              return (
                <div
                  key={measurement.key}
                  className="grid grid-cols-[1.3fr_1fr_1fr_1fr] gap-3 border-b border-ink/10 px-4 py-3 text-sm last:border-b-0"
                >
                  <span className="font-semibold">{measurement.label}</span>
                  <span>{formatDegrees(difference.before)}</span>
                  <span>{formatDegrees(difference.after)}</span>
                  <span className="font-semibold">{formatChange(difference.change)}</span>
                </div>
              );
            })}
          </div>
        </section>
      ) : null}
    </section>
  );
}

function formatDegrees(value: number): string {
  return `${formatNumber(value)} degrees`;
}

function formatChange(value: number): string {
  if (value > 0) {
    return `+${formatNumber(value)} degrees`;
  }

  return `${formatNumber(value)} degrees`;
}

function formatNumber(value: number): string {
  return Number.isInteger(value) ? value.toString() : value.toFixed(1);
}
