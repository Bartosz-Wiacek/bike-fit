"use client";

import { type FormEvent, useState, useTransition } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  type BikeType,
  type FitGoal,
  createFitSession,
  extractFrames,
  uploadVideo
} from "@/lib/api";

const checklist = [
  "Camera is placed from the side.",
  "Camera is at saddle or hip height.",
  "Camera is 2 to 3 meters away.",
  "Full rider and full bike are visible.",
  "Lighting is good and the phone is stable.",
  "The rider holds the target position for at least 10 seconds.",
  "The video is around 20 to 30 seconds."
];

const bikeTypeOptions: Array<{ value: BikeType; label: string }> = [
  { value: "road", label: "Road" },
  { value: "triathlon_aero", label: "Triathlon / Aero" }
];

const goalOptions: Array<{ value: FitGoal; label: string }> = [
  { value: "comfort", label: "Comfort" },
  { value: "balanced", label: "Balanced" },
  { value: "performance", label: "Performance" }
];

export default function NewAnalysisPage() {
  const router = useRouter();
  const [bikeType, setBikeType] = useState<BikeType>("road");
  const [goal, setGoal] = useState<FitGoal>("balanced");
  const [notes, setNotes] = useState("");
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [hasAcceptedUploadTerms, setHasAcceptedUploadTerms] = useState(false);
  const [fitId, setFitId] = useState<string | null>(null);
  const [uploadedFilename, setUploadedFilename] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isExtracting, startExtractTransition] = useTransition();

  function handleVideoFileChange(file: File | null) {
    setVideoFile(file);
    // A new file starts a fresh session, so clear any prior upload state and
    // re-enable the submit button (which stays disabled after a success).
    setFitId(null);
    setUploadedFilename(null);
    setStatusMessage(null);
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }

    setError(null);
    setStatusMessage(null);

    if (!videoFile) {
      setError("Select an mp4, mov, or webm video before continuing.");
      return;
    }

    if (!hasAcceptedUploadTerms) {
      setError("Confirm the upload terms before continuing.");
      return;
    }

    setIsSubmitting(true);
    try {
      setStatusMessage("Creating fit session...");
      const fitSession = await createFitSession({
        bikeType,
        goal,
        notes: notes.trim() ? notes.trim() : null
      });

      setStatusMessage("Uploading video...");
      await uploadVideo(fitSession.id, videoFile);
      setFitId(fitSession.id);
      setUploadedFilename(videoFile.name);
      setStatusMessage("Video uploaded. Extract candidate frames when ready.");
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Upload failed.");
      setFitId(null);
      setUploadedFilename(null);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleExtractFrames() {
    if (!fitId) {
      setError("Create a fit session and upload a video first.");
      return;
    }

    setError(null);
    setStatusMessage("Extracting candidate frames...");
    startExtractTransition(async () => {
      try {
        const response = await extractFrames(fitId, 24);
        router.push(`/fits/${response.fitId}/frames`);
      } catch (caughtError) {
        setError(caughtError instanceof Error ? caughtError.message : "Frame extraction failed.");
        setStatusMessage(null);
      }
    });
  }

  return (
    <section className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr]">
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-clay lg:col-span-2">New analysis</p>

      <div className="rounded-3xl border border-ink/10 bg-paper/80 p-6">
        <h2 className="text-lg font-semibold">Before uploading</h2>
        <p className="mt-3 text-sm leading-6 text-ink/70">
          Use a side-view indoor trainer video. This tool provides basic measurements only and is
          not a professional bike fit or medical diagnosis. For adults only.
        </p>
        <ul className="mt-4 space-y-3">
          {checklist.map((item) => (
            <li key={item} className="rounded-2xl bg-white/55 p-3 text-sm text-ink/75">
              {item}
            </li>
          ))}
        </ul>
      </div>

      <form onSubmit={handleSubmit} className="rounded-3xl border border-ink/10 bg-paper/80 p-6">
        <h1 className="text-3xl font-bold tracking-tight">Upload your ride</h1>
        <p className="mt-3 text-sm leading-6 text-ink/70">
          Choose an MP4, MOV or WebM video. The default limits are 200 MB and 30 seconds.
        </p>

        <fieldset disabled={isSubmitting || isExtracting} className="mt-6 grid min-w-0 gap-5">
          <label className="grid gap-2 text-sm font-semibold">
            Bike type
            <select
              disabled={fitId !== null}
              value={bikeType}
              onChange={(event) => setBikeType(event.target.value as BikeType)}
              className="rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 font-normal text-ink outline-none focus:border-clay"
            >
              {bikeTypeOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="grid gap-2 text-sm font-semibold">
            Goal
            <select
              disabled={fitId !== null}
              value={goal}
              onChange={(event) => setGoal(event.target.value as FitGoal)}
              className="rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 font-normal text-ink outline-none focus:border-clay"
            >
              {goalOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="grid gap-2 text-sm font-semibold">
            Optional notes
            <textarea
              maxLength={2000}
              disabled={fitId !== null}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              rows={4}
              className="resize-none rounded-2xl border border-ink/15 bg-white/70 px-4 py-3 font-normal text-ink outline-none focus:border-clay"
              placeholder="Example: First baseline fit check"
            />
          </label>

          <label className="grid gap-2 text-sm font-semibold">
            Video file
            <input
              type="file"
              accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
              onChange={(event) => handleVideoFileChange(event.target.files?.[0] ?? null)}
              className="rounded-2xl border border-dashed border-ink/25 bg-white/70 px-4 py-3 text-sm font-normal text-ink file:mr-4 file:rounded-full file:border-0 file:bg-ink file:px-4 file:py-2 file:text-paper"
            />
          </label>

          <div className="rounded-2xl border border-ink/15 bg-white/70 p-4">
            <div className="flex gap-3">
              <input
                id="upload-confirmation"
                type="checkbox"
                required
                checked={hasAcceptedUploadTerms}
                onChange={(event) => setHasAcceptedUploadTerms(event.target.checked)}
                aria-describedby="upload-confirmation-help"
                className="mt-1 h-4 w-4 shrink-0 rounded border-ink/30 text-ink accent-ink"
              />
              <div className="space-y-2 text-sm leading-6 text-ink/75">
                <label htmlFor="upload-confirmation" className="font-semibold text-ink">
                  I confirm that I am at least 18, I have the right to upload this video, the video
                  does not include children, bystanders, or unnecessary sensitive information, and I
                  agree to the Terms and Privacy Policy.
                </label>
                <p id="upload-confirmation-help">
                  Review the{" "}
                  <Link href="/terms" className="font-semibold text-ink underline-offset-4 hover:underline">
                    Terms
                  </Link>{" "}
                  and{" "}
                  <Link
                    href="/privacy"
                    className="font-semibold text-ink underline-offset-4 hover:underline"
                  >
                    Privacy Policy
                  </Link>{" "}
                  before uploading. Minors must not use this software.
                </p>
              </div>
            </div>
          </div>
        </fieldset>

        {error ? (
          <p role="alert" className="mt-5 rounded-2xl border border-red-900/20 bg-red-50 px-4 py-3 text-sm text-red-900">
            {error}
          </p>
        ) : null}

        {statusMessage ? (
          <p role="status" className="mt-5 rounded-2xl border border-moss/20 bg-white/60 px-4 py-3 text-sm text-ink/75">
            {statusMessage}
          </p>
        ) : null}

        {uploadedFilename ? (
          <p className="mt-3 text-sm text-ink/65">Uploaded: {uploadedFilename}</p>
        ) : null}

        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="submit"
            disabled={isSubmitting || isExtracting || fitId !== null}
            className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? "Uploading..." : fitId ? "Video uploaded" : "Upload your ride"}
          </button>
          <button
            type="button"
            onClick={handleExtractFrames}
            disabled={!fitId || isSubmitting || isExtracting}
            className="rounded-full border border-ink/20 px-5 py-3 text-sm font-semibold transition hover:border-ink/50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isExtracting ? "Extracting frames..." : "Extract frames"}
          </button>
        </div>
      </form>
    </section>
  );
}
