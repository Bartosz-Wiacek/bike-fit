import Link from "next/link";

const flowSteps = [
  "Read the recording checklist.",
  "Upload a side-view indoor trainer video.",
  "Select bottom, top, and stable frames manually.",
  "Review measurements, overlays, warnings, and recommendations.",
  "Record again after a small adjustment and compare results."
];

export default function HomePage() {
  return (
    <section className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-start">
      <div className="rounded-3xl border border-ink/10 bg-paper/80 p-8 shadow-sm">
        <p className="mb-4 text-sm font-semibold uppercase tracking-[0.2em] text-clay">
          MVP skeleton
        </p>
        <h1 className="max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
          Check a side-view cycling position from a trainer video.
        </h1>
        <p className="mt-5 max-w-2xl text-lg leading-8 text-ink/75">
          Upload a side-view cycling video from an indoor trainer and receive basic bike fit
          measurements and cautious suggestions. Real upload and analysis are not implemented yet.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/new"
            className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85"
          >
            Start analysis
          </Link>
          <Link
            href="/compare"
            className="rounded-full border border-ink/20 px-5 py-3 text-sm font-semibold transition hover:border-ink/50"
          >
            Compare placeholders
          </Link>
        </div>
      </div>

      <aside className="rounded-3xl border border-ink/10 bg-white/45 p-6">
        <h2 className="text-lg font-semibold">Documented MVP flow</h2>
        <ol className="mt-4 space-y-3 text-sm leading-6 text-ink/75">
          {flowSteps.map((step) => (
            <li key={step} className="rounded-2xl bg-paper/70 p-3">
              {step}
            </li>
          ))}
        </ol>
      </aside>
    </section>
  );
}
