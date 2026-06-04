"use client";

import { useState } from "react";

import { FitReportFrame, FrameType, assetUrl } from "@/lib/api";

type ReportFrameGalleryProps = {
  frames: Record<FrameType, FitReportFrame>;
};

const frameTypes: Array<{ key: FrameType; label: string }> = [
  { key: "bottom", label: "Bottom pedal frame" },
  { key: "top", label: "Top pedal frame" },
  { key: "stable", label: "Stable riding frame" }
];

type PreviewFrame = {
  label: string;
  frameId: string;
  imageUrl: string;
  isOverlay: boolean;
};

export function ReportFrameGallery({ frames }: ReportFrameGalleryProps) {
  const [previewFrame, setPreviewFrame] = useState<PreviewFrame | null>(null);
  const cacheKey = Date.now();

  return (
    <>
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        {frameTypes.map((frameType) => {
          const frame = frames[frameType.key];
          const imageUrl = frame.overlayImageUrl || frame.imageUrl;
          const preview = {
            label: frameType.label,
            frameId: frame.frameId,
            imageUrl,
            isOverlay: Boolean(frame.overlayImageUrl)
          };

          return (
            <article
              key={frameType.key}
              className="overflow-hidden rounded-3xl border border-ink/10 bg-paper/80"
            >
              <button
                type="button"
                onClick={() => setPreviewFrame(preview)}
                className="block w-full text-left"
              >
                <img
                  src={cacheBust(assetUrl(imageUrl), cacheKey)}
                  alt={`${frameType.label} ${frame.frameId}`}
                  className="aspect-video w-full bg-white/50 object-cover transition hover:opacity-90"
                />
              </button>
              <div className="p-4">
                <h3 className="font-semibold">{frameType.label}</h3>
                <p className="mt-1 font-mono text-sm text-ink/65">{frame.frameId}</p>
                {frame.overlayImageUrl ? (
                  <p className="mt-2 text-xs font-semibold uppercase tracking-[0.16em] text-moss">
                    Overlay shown · click image to enlarge
                  </p>
                ) : (
                  <p className="mt-2 text-xs text-ink/60">Original frame shown · click image to enlarge</p>
                )}
              </div>
            </article>
          );
        })}
      </div>

      {previewFrame ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`${previewFrame.label} preview`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink/75 p-4"
          onClick={() => setPreviewFrame(null)}
        >
          <div
            className="max-h-[92vh] w-full max-w-6xl overflow-auto rounded-3xl bg-paper shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink/10 p-4">
              <div>
                <h2 className="text-lg font-bold">{previewFrame.label}</h2>
                <p className="font-mono text-sm text-ink/65">{previewFrame.frameId}</p>
              </div>
              <button
                type="button"
                onClick={() => setPreviewFrame(null)}
                className="rounded-full border border-ink/20 px-4 py-2 text-sm font-semibold transition hover:border-ink/50"
              >
                Close preview
              </button>
            </div>
            <img
              src={cacheBust(assetUrl(previewFrame.imageUrl), cacheKey)}
              alt={`${previewFrame.label} ${previewFrame.frameId}`}
              className="max-h-[78vh] w-full bg-white/50 object-contain"
            />
            <p className="border-t border-ink/10 p-4 text-sm text-ink/65">
              {previewFrame.isOverlay
                ? "Showing pose and angle overlay."
                : "Showing original selected frame."}
            </p>
          </div>
        </div>
      ) : null}
    </>
  );
}

function cacheBust(url: string, cacheKey: number): string {
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}v=${cacheKey}`;
}
