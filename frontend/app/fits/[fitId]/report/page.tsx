import Link from "next/link";

import {
  FitReport,
  MeasurementName,
  MeasurementValue,
  getFitReport
} from "@/lib/api";
import { ReportFrameGallery } from "./report-frame-gallery";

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
        <div className="flex flex-wrap gap-3">
          <Link
            href={`/fits/${fitId}/frames`}
            className="inline-flex w-fit rounded-full border border-ink/20 px-5 py-3 text-sm font-semibold text-ink transition hover:bg-ink/5"
          >
            Review frames and reanalyze
          </Link>
          <Link
            href="/new"
            className="inline-flex w-fit rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85"
          >
            Start another recording
          </Link>
        </div>
      </div>

      <Summary report={report} />

      <section className="mt-8">
        <h2 className="text-xl font-bold">Selected frames</h2>
        <ReportFrameGallery frames={report.frames} />
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-bold">Measurements</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {measurements.map((measurement) => (
            <MeasurementCard
              key={measurement.key}
              measurementName={measurement.key}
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
  measurementName,
  label,
  description,
  measurement
}: {
  measurementName: MeasurementName;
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
        <div className="flex flex-col items-end gap-2">
          <span className="rounded-full bg-white/70 px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-ink/70">
            {formatToken(measurement.status)}
          </span>
          {measurement.confidence ? (
            <span
              className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] ${
                measurement.confidence === "low"
                  ? "bg-amber-100 text-amber-900"
                  : "bg-white/70 text-ink/70"
              }`}
            >
              {measurement.confidence} confidence
            </span>
          ) : null}
        </div>
      </div>

      <p className="mt-5 text-4xl font-bold tracking-tight">
        {formatNumber(measurement.value)}
        <span className="ml-2 text-base font-semibold text-ink/55">degrees</span>
      </p>

      <div className="mt-5">
        <AngleDiagram measurementName={measurementName} value={measurement.value} />
      </div>

      {measurement.targetRange ? (
        <RangeBar measurement={measurement} />
      ) : (
        <p className="mt-3 text-sm text-ink/70">Informational measurement, no target range.</p>
      )}
    </article>
  );
}

function AngleDiagram({
  measurementName,
  value
}: {
  measurementName: MeasurementName;
  value: number;
}) {
  const diagram = angleDiagrams[measurementName];
  const arcStart = pointBetween(diagram.vertex, diagram.start, 0.34);
  const arcEnd = pointBetween(diagram.vertex, diagram.end, 0.34);

  return (
    <svg
      viewBox="0 0 140 110"
      role="img"
      aria-label={`${formatToken(measurementName)} angle diagram`}
      className="h-36 w-full rounded-2xl bg-white/55"
    >
      <line
        x1={diagram.start.x}
        y1={diagram.start.y}
        x2={diagram.vertex.x}
        y2={diagram.vertex.y}
        stroke="#17211b"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <line
        x1={diagram.vertex.x}
        y1={diagram.vertex.y}
        x2={diagram.end.x}
        y2={diagram.end.y}
        stroke="#17211b"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <path
        d={`M ${arcStart.x} ${arcStart.y} Q ${diagram.vertex.x} ${diagram.vertex.y} ${arcEnd.x} ${arcEnd.y}`}
        fill="none"
        stroke="#b66a45"
        strokeWidth="4"
        strokeLinecap="round"
      />
      {[diagram.start, diagram.vertex, diagram.end].map((point, index) => (
        <circle key={`${point.label}-${index}`} cx={point.x} cy={point.y} r="5" fill="#2f8f5b" />
      ))}
      {[diagram.start, diagram.vertex, diagram.end].map((point, index) => (
        <text
          key={`${point.label}-label-${index}`}
          x={point.labelX}
          y={point.labelY}
          fill="#17211b"
          fontSize="9"
          fontWeight="700"
        >
          {point.label}
        </text>
      ))}
      <text x="74" y="30" fill="#b66a45" fontSize="18" fontWeight="800">
        {formatNumber(value)}°
      </text>
    </svg>
  );
}

function RangeBar({ measurement }: { measurement: MeasurementValue }) {
  if (!measurement.targetRange) {
    return null;
  }

  const { min, max } = measurement.targetRange;
  const padding = Math.max(6, (max - min) * 0.25);
  const displayMin = min - padding;
  const displayMax = max + padding;
  const markerPosition = clamp(
    ((measurement.value - displayMin) / (displayMax - displayMin)) * 100,
    0,
    100
  );

  return (
    <div className="mt-5">
      <div className="mb-2 flex items-center justify-between text-xs font-semibold text-ink/65">
        <span>{formatNumber(min)}°</span>
        <span>Recommended range</span>
        <span>{formatNumber(max)}°</span>
      </div>
      <div className="relative h-5 rounded-full bg-gradient-to-r from-red-400 via-lime-300 to-red-400">
        <span
          className="absolute top-1/2 h-7 w-1 -translate-y-1/2 rounded-full bg-ink shadow-sm"
          style={{ left: `calc(${markerPosition}% - 2px)` }}
        />
      </div>
      <p className="mt-2 text-sm text-ink/70">
        Measured value: {formatNumber(measurement.value)} degrees
      </p>
    </div>
  );
}

type DiagramPoint = {
  x: number;
  y: number;
  label: string;
  labelX: number;
  labelY: number;
};

type AngleDiagramConfig = {
  start: DiagramPoint;
  vertex: DiagramPoint;
  end: DiagramPoint;
};

const angleDiagrams: Record<MeasurementName, AngleDiagramConfig> = {
  kneeAngleBottom: {
    start: { x: 34, y: 32, label: "hip", labelX: 20, labelY: 24 },
    vertex: { x: 66, y: 70, label: "knee", labelX: 48, labelY: 92 },
    end: { x: 106, y: 78, label: "ankle", labelX: 100, labelY: 98 }
  },
  hipAngleTop: {
    start: { x: 48, y: 28, label: "shoulder", labelX: 20, labelY: 20 },
    vertex: { x: 68, y: 62, label: "hip", labelX: 54, labelY: 86 },
    end: { x: 104, y: 82, label: "knee", labelX: 98, labelY: 100 }
  },
  torsoAngle: {
    start: { x: 112, y: 86, label: "horizontal", labelX: 88, labelY: 102 },
    vertex: { x: 34, y: 86, label: "hip", labelX: 24, labelY: 102 },
    end: { x: 74, y: 34, label: "shoulder", labelX: 60, labelY: 24 }
  },
  shoulderAngle: {
    start: { x: 42, y: 78, label: "hip", labelX: 30, labelY: 98 },
    vertex: { x: 70, y: 42, label: "shoulder", labelX: 48, labelY: 28 },
    end: { x: 106, y: 72, label: "elbow", labelX: 98, labelY: 94 }
  },
  elbowAngle: {
    start: { x: 42, y: 42, label: "shoulder", labelX: 18, labelY: 28 },
    vertex: { x: 78, y: 64, label: "elbow", labelX: 66, labelY: 88 },
    end: { x: 112, y: 42, label: "wrist", labelX: 104, labelY: 28 }
  }
};

function pointBetween(from: DiagramPoint, to: DiagramPoint, amount: number) {
  return {
    x: from.x + (to.x - from.x) * amount,
    y: from.y + (to.y - from.y) * amount
  };
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

function formatToken(value: string): string {
  return value.replaceAll("_", " ");
}

function formatNumber(value: number): string {
  return Number.isInteger(value) ? value.toString() : value.toFixed(1);
}
