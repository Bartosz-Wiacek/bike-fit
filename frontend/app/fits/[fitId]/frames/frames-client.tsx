"use client";

import { useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import {
  ExtractedFrame,
  FitSession,
  analyzeFitSession,
  assetUrl,
  getFitSession,
  saveSelectedFrames
} from "@/lib/api";

type FramesClientProps = {
  fitId: string;
};

const selectionTypes = [
  {
    key: "bottomFrameId",
    title: "Bottom pedal frame",
    description: "Choose the frame where the leg is close to maximum extension."
  },
  {
    key: "topFrameId",
    title: "Top pedal frame",
    description: "Choose the frame where the knee is near the highest point."
  },
  {
    key: "stableFrameId",
    title: "Stable riding frame",
    description: "Choose a normal target riding position frame."
  }
] as const;

type SelectionKey = (typeof selectionTypes)[number]["key"];

type SelectedFrameState = Record<SelectionKey, string>;

const emptySelection: SelectedFrameState = {
  bottomFrameId: "",
  topFrameId: "",
  stableFrameId: ""
};

export function FramesClient({ fitId }: FramesClientProps) {
  const router = useRouter();
  const [fitSession, setFitSession] = useState<FitSession | null>(null);
  const [frames, setFrames] = useState<ExtractedFrame[]>([]);
  const [selectedFrames, setSelectedFrames] = useState<SelectedFrameState>(emptySelection);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, startSaveTransition] = useTransition();
  const [isAnalyzing, startAnalyzeTransition] = useTransition();

  useEffect(() => {
    let active = true;

    async function loadFrames() {
      setIsLoading(true);
      setError(null);
      try {
        const loadedFitSession = await getFitSession(fitId);
        if (!active) {
          return;
        }

        const loadedFrames = loadedFitSession.frames ?? [];
        setFitSession(loadedFitSession);
        setFrames(loadedFrames);
        setSelectedFrames({
          bottomFrameId: loadedFitSession.selectedFrames?.bottom ?? "",
          topFrameId: loadedFitSession.selectedFrames?.top ?? "",
          stableFrameId: loadedFitSession.selectedFrames?.stable ?? ""
        });
      } catch (caughtError) {
        if (active) {
          setError(caughtError instanceof Error ? caughtError.message : "Failed to load frames.");
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    loadFrames();

    return () => {
      active = false;
    };
  }, [fitId]);

  const canSave = Boolean(
    selectedFrames.bottomFrameId && selectedFrames.topFrameId && selectedFrames.stableFrameId
  );

  function updateSelection(key: SelectionKey, frameId: string) {
    setSelectedFrames((current) => ({
      ...current,
      [key]: frameId
    }));
  }

  function handleSaveSelection() {
    if (!canSave) {
      setError("Select bottom, top, and stable frames before saving.");
      return;
    }

    setError(null);
    setStatusMessage("Saving selected frames...");
    startSaveTransition(async () => {
      try {
        const response = await saveSelectedFrames(fitId, selectedFrames);
        setStatusMessage("Selected frames saved. Run analysis when ready.");
        setFitSession((current) =>
          current
            ? {
                ...current,
                status: response.status,
                selectedFrames: response.selectedFrames
              }
            : current
        );
      } catch (caughtError) {
        setStatusMessage(null);
        setError(caughtError instanceof Error ? caughtError.message : "Failed to save frames.");
      }
    });
  }

  function handleAnalyze() {
    if (!canSave) {
      setError("Select bottom, top, and stable frames before analysis.");
      return;
    }

    setError(null);
    setStatusMessage("Running pose analysis and generating report...");
    startAnalyzeTransition(async () => {
      try {
        await saveSelectedFrames(fitId, selectedFrames);
        await analyzeFitSession(fitId);
        router.push(`/fits/${fitId}/report`);
      } catch (caughtError) {
        setStatusMessage(null);
        setError(caughtError instanceof Error ? caughtError.message : "Failed to analyze fit.");
      }
    });
  }

  return (
    <section className="max-w-6xl">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-clay">Frame selection</p>
      <h1 className="mt-3 text-3xl font-bold tracking-tight">Select key frames</h1>
      <p className="mt-4 max-w-3xl text-ink/75">
        Fit session <span className="font-mono">{fitId}</span>. Pick the manually selected frames
        used later for pose analysis: bottom pedal, top pedal, and stable riding position.
      </p>

      {fitSession ? (
        <p className="mt-3 text-sm text-ink/60">Current status: {fitSession.status}</p>
      ) : null}

      <div className="mt-8 grid gap-4 md:grid-cols-3">
        {selectionTypes.map((selectionType) => (
          <label
            key={selectionType.key}
            className="rounded-3xl border border-ink/10 bg-paper/80 p-5"
          >
            <span className="font-semibold">{selectionType.title}</span>
            <span className="mt-2 block text-sm leading-6 text-ink/70">
              {selectionType.description}
            </span>
            <select
              value={selectedFrames[selectionType.key]}
              onChange={(event) => updateSelection(selectionType.key, event.target.value)}
              disabled={isLoading || !frames.length}
              className="mt-4 w-full rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 text-sm outline-none focus:border-clay disabled:cursor-not-allowed disabled:opacity-60"
            >
              <option value="">Select a frame</option>
              {frames.map((frame) => (
                <option key={frame.id} value={frame.id}>
                  {frame.id} at {frame.timestampSeconds.toFixed(2)}s
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>

      {error ? (
        <p className="mt-6 rounded-2xl border border-red-900/20 bg-red-50 px-4 py-3 text-sm text-red-900">
          {error}
        </p>
      ) : null}

      {statusMessage ? (
        <p className="mt-6 rounded-2xl border border-moss/20 bg-white/60 px-4 py-3 text-sm text-ink/75">
          {statusMessage}
        </p>
      ) : null}

      {isLoading ? <p className="mt-8 text-sm text-ink/70">Loading candidate frames...</p> : null}

      {!isLoading && !frames.length ? (
        <p className="mt-8 rounded-2xl border border-ink/10 bg-paper/80 p-5 text-sm text-ink/75">
          No extracted frames found for this fit session. Return to the upload flow and extract
          candidate frames first.
        </p>
      ) : null}

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {frames.map((frame) => {
          const selectedLabels = selectionTypes
            .filter((selectionType) => selectedFrames[selectionType.key] === frame.id)
            .map((selectionType) => selectionType.title.replace(" frame", ""));

          return (
            <button
              key={frame.id}
              type="button"
              onClick={() => {
                const nextEmptySelection = selectionTypes.find(
                  (selectionType) => !selectedFrames[selectionType.key]
                );
                if (nextEmptySelection) {
                  updateSelection(nextEmptySelection.key, frame.id);
                }
              }}
              className="overflow-hidden rounded-3xl border border-ink/10 bg-paper/80 text-left transition hover:border-ink/40"
            >
              <img
                src={assetUrl(frame.imageUrl)}
                alt={`${frame.id} at ${frame.timestampSeconds.toFixed(2)} seconds`}
                className="aspect-video w-full bg-white/50 object-cover"
              />
              <span className="block p-4">
                <span className="block font-mono text-sm font-semibold">{frame.id}</span>
                <span className="mt-1 block text-sm text-ink/65">
                  {frame.timestampSeconds.toFixed(2)} seconds
                </span>
                {selectedLabels.length ? (
                  <span className="mt-3 block rounded-full bg-moss/15 px-3 py-1 text-xs font-semibold text-ink">
                    {selectedLabels.join(", ")}
                  </span>
                ) : null}
              </span>
            </button>
          );
        })}
      </div>

      <div className="mt-8 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleSaveSelection}
          disabled={!canSave || isSaving}
          className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSaving ? "Saving..." : "Save selected frames"}
        </button>
        <button
          type="button"
          onClick={handleAnalyze}
          disabled={!canSave || isAnalyzing || isSaving}
          className="rounded-full border border-ink/20 px-5 py-3 text-sm font-semibold transition hover:border-ink/50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isAnalyzing ? "Analyzing..." : "Analyze and view report"}
        </button>
      </div>
    </section>
  );
}
