"use client";

import { type FormEvent, useState, useTransition } from "react";

import {
  type CompareSessionsResponse,
  type MeasurementName,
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
    setComparison(null);
    if (before && before === after) {
      setError("Choose two different recordings.");
      return;
    }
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
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-clay">Compare</p>
      <h1 className="mt-3 text-3xl font-bold tracking-tight">Before and after comparison</h1>
      <p className="mt-4 max-w-3xl text-ink/75">
        Copy the private ID from each report. Only angles with medium or high confidence in both reports are shown.
      </p>

      <form
        onSubmit={handleSubmit}
        className="mt-8 grid gap-4 rounded-3xl border border-ink/10 bg-paper/80 p-5 md:grid-cols-[1fr_1fr_auto]"
      >
        <label className="block">
          <span className="text-sm font-semibold">Before fit ID</span>
          <input
            value={beforeFitId}
            disabled={isPending}
            onChange={(event) => { setComparison(null); setError(null); setBeforeFitId(event.target.value); }}
            placeholder="fit_..."
            className="mt-2 w-full rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 text-sm outline-none focus:border-clay"
          />
        </label>
        <label className="block">
          <span className="text-sm font-semibold">After fit ID</span>
          <input
            value={afterFitId}
            disabled={isPending}
            onChange={(event) => { setComparison(null); setError(null); setAfterFitId(event.target.value); }}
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
        <p role="alert" className="mt-6 rounded-2xl border border-red-900/20 bg-red-50 px-4 py-3 text-sm text-red-900">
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

          <div className="mt-5 overflow-x-auto rounded-3xl border border-ink/10 bg-paper/80">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Shared angles in degrees</caption>
              <thead className="bg-white/40">
                <tr>{["Angle", "Before", "After", "Change"].map(label =>
                  <th scope="col" className="p-2 sm:p-4" key={label}>{label}</th>
                )}</tr>
              </thead>
              <tbody>
                {measurements.map(({key, label}) => {
                  const value = comparison.differences[key];
                  return value ? (
                    <tr key={key} className="border-t border-ink/10">
                      <th scope="row" className="p-2 sm:p-4">{label}</th>
                      <td className="p-2 sm:p-4">{formatDegrees(value.before)}</td>
                      <td className="p-2 sm:p-4">{formatDegrees(value.after)}</td>
                      <td className="p-2 font-semibold sm:p-4">{formatChange(value.change)}</td>
                    </tr>
                  ) : null;
                })}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </section>
  );
}

function formatDegrees(value: number): string {
  return `${formatNumber(value)}°`;
}

function formatChange(value: number): string {
  if (value > 0) {
    return `+${formatNumber(value)}°`;
  }

  return `${formatNumber(value)}°`;
}

function formatNumber(value: number): string {
  return Number.isInteger(value) ? value.toString() : value.toFixed(1);
}
