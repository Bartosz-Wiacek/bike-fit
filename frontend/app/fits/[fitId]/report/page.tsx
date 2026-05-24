import Link from "next/link";

import {
  FitReport,
  FrameType,
  MeasurementName,
  MeasurementValue,
  assetUrl,
  getFitReport
} from "@/lib/api";

type ReportPageProps = {
  params: Promise<{
    fitId: string;
  }>;
};

const measurements: Array<{ key: MeasurementName; label: string; description: string }> = [
  {
    key: "kneeAngleBottom",
    label: "Knee angle at bottom",
    description: "Hip to knee to ankle, selected bottom pedal frame."
  },
  {
    key: "hipAngleTop",
    label: "Hip angle at top",
    description: "Shoulder to hip to knee, selected top pedal frame."
  },
  {
    key: "torsoAngle",
    label: "Torso angle",
    description: "Hip to shoulder, selected stable riding frame."
  },
  {
    key: "shoulderAngle",
    label: "Shoulder angle",
    description: "Hip to shoulder to elbow, selected stable riding frame."
  },
  {
    key: "elbowAngle",
    label: "Elbow angle",
    description: "Shoulder to elbow to wrist, selected stable riding frame."
  }
];

const frameTypes: Array<{ key: FrameType; label: string }> = [
  { key: "bottom", label: "Bottom pedal frame" },
  { key: "top", label: "Top pedal frame" },
  { key: "stable", label: "Stable riding frame" }
];

export default async function ReportPage({ params }: ReportPageProps) {
  const { fitId } = await params;
  const report = await getFitReport(fitId);

  return (
    <section className="max-w-6xl">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-clay">Report</p>
      <div className="mt-3 flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Fit report</h1>
          <p className="mt-3 max-w-3xl text-ink/75">
            Fit session <span className="font-mono">{fitId}</span>. These are starter MVP
            measurements from the manually selected frames.
          </p>
        </div>
        <Link
          href="/new"
          className="inline-flex w-fit rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85"
        >
          Start another recording
        </Link>
      </div>

      <Summary report={report} />

      <section className="mt-8">
        <h2 className="text-xl font-bold">Selected frames</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {frameTypes.map((frameType) => {
            const frame = report.frames[frameType.key];
            const imageUrl = frame.overlayImageUrl || frame.imageUrl;

            return (
              <article
                key={frameType.key}
                className="overflow-hidden rounded-3xl border border-ink/10 bg-paper/80"
              >
                <img
                  src={assetUrl(imageUrl)}
                  alt={`${frameType.label} ${frame.frameId}`}
                  className="aspect-video w-full bg-white/50 object-cover"
                />
                <div className="p-4">
                  <h3 className="font-semibold">{frameType.label}</h3>
                  <p className="mt-1 font-mono text-sm text-ink/65">{frame.frameId}</p>
                  {frame.overlayImageUrl ? (
                    <p className="mt-2 text-xs font-semibold uppercase tracking-[0.16em] text-moss">
                      Overlay shown
                    </p>
                  ) : (
                    <p className="mt-2 text-xs text-ink/60">Original frame shown</p>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-bold">Measurements</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {measurements.map((measurement) => (
            <MeasurementCard
              key={measurement.key}
              label={measurement.label}
              description={measurement.description}
              measurement={report.measurements[measurement.key]}
            />
          ))}
        </div>
      </section>

      <section className="mt-10 grid gap-5 lg:grid-cols-[1.2fr_0.8fr]">
        <div>
          <h2 className="text-xl font-bold">Recommendations</h2>
          <div className="mt-4 space-y-3">
            {report.recommendations.length ? (
              report.recommendations.map((recommendation, index) => (
                <article
                  key={`${recommendation.area}-${index}`}
                  className="rounded-3xl border border-ink/10 bg-paper/80 p-5"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold">{formatToken(recommendation.area)}</h3>
                    <span className="rounded-full bg-clay/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-clay">
                      {recommendation.severity}
                    </span>
                  </div>
                  <p className="mt-3 text-sm leading-6 text-ink/75">{recommendation.message}</p>
                  {recommendation.nextAction ? (
                    <p className="mt-3 rounded-2xl bg-white/60 px-4 py-3 text-sm font-semibold text-ink">
                      {recommendation.nextAction}
                    </p>
                  ) : null}
                </article>
              ))
            ) : (
              <p className="rounded-3xl border border-ink/10 bg-paper/80 p-5 text-sm text-ink/70">
                No adjustment recommendations were generated.
              </p>
            )}
          </div>
        </div>

        <div>
          <h2 className="text-xl font-bold">Warnings</h2>
          <div className="mt-4 space-y-3">
            {report.warnings.length ? (
              report.warnings.map((warning) => (
                <article
                  key={`${warning.code}-${warning.message}`}
                  className="rounded-3xl border border-amber-900/15 bg-amber-50/70 p-5"
                >
                  <h3 className="font-mono text-sm font-semibold">{warning.code}</h3>
                  <p className="mt-2 text-sm leading-6 text-ink/75">{warning.message}</p>
                </article>
              ))
            ) : (
              <p className="rounded-3xl border border-ink/10 bg-paper/80 p-5 text-sm text-ink/70">
                No warnings were returned.
              </p>
            )}
          </div>
        </div>
      </section>

      <div className="mt-10 rounded-3xl border border-ink/10 bg-paper/80 p-5 text-sm leading-6 text-ink/70">
        This MVP provides basic side-view measurements only. It is not a professional bike fit,
        medical diagnosis, or injury prevention guarantee. Make small adjustments cautiously.
      </div>
    </section>
  );
}

function Summary({ report }: { report: FitReport }) {
  return (
    <section className="mt-8 rounded-3xl border border-ink/10 bg-paper/85 p-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="rounded-full bg-moss/15 px-3 py-1 text-xs font-semibold uppercase tracking-[0.16em] text-ink">
          {formatToken(report.summary.status)}
        </span>
        <span className="text-sm text-ink/60">
          {formatToken(report.bikeType)} · {formatToken(report.goal)}
        </span>
      </div>
      <p className="mt-4 max-w-3xl text-lg font-semibold leading-7">{report.summary.message}</p>
    </section>
  );
}

function MeasurementCard({
  label,
  description,
  measurement
}: {
  label: string;
  description: string;
  measurement: MeasurementValue;
}) {
  return (
    <article className="rounded-3xl border border-ink/10 bg-paper/80 p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="font-semibold">{label}</h3>
          <p className="mt-1 text-sm text-ink/65">{description}</p>
        </div>
        <span className="rounded-full bg-white/70 px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-ink/70">
          {formatToken(measurement.status)}
        </span>
      </div>

      <p className="mt-5 text-4xl font-bold tracking-tight">
        {formatNumber(measurement.value)}
        <span className="ml-2 text-base font-semibold text-ink/55">degrees</span>
      </p>

      {measurement.targetRange ? (
        <p className="mt-3 text-sm text-ink/70">
          Target range: {formatNumber(measurement.targetRange.min)} to{" "}
          {formatNumber(measurement.targetRange.max)} degrees
        </p>
      ) : (
        <p className="mt-3 text-sm text-ink/70">Informational measurement, no target range.</p>
      )}
    </article>
  );
}

function formatToken(value: string): string {
  return value.replaceAll("_", " ");
}

function formatNumber(value: number): string {
  return Number.isInteger(value) ? value.toString() : value.toFixed(1);
}
