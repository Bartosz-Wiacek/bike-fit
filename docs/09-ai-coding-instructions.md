# AI Coding Instructions

## Purpose

This document gives instructions for AI coding agents working on this project.

The goal is to keep implementation focused, boring, and working.

Do not expand the project scope without explicit instruction.

## Project Summary

Build a web app that analyzes side-view cycling videos from an indoor trainer.

The app should:

1. Accept a video upload.
2. Extract candidate frames.
3. Let the user manually select key frames.
4. Run pose estimation with MediaPipe.
5. Calculate bike-fit-related angles.
6. Generate rule-based recommendations.
7. Show a report with overlays.
8. Support before/after comparison.

## Core Rule

Do not invent new product features.

Use the documentation in `/docs` as the source of truth.

## Required Stack

Frontend:

```txt
Next.js
React
TypeScript
Tailwind
shadcn/ui
pnpm
```

Backend:

```txt
Python
FastAPI
MediaPipe
OpenCV
ffmpeg
NumPy
Pydantic
```

Storage:

```txt
Local file storage first
Postgres later if needed
```

## Package Manager

Use:

```txt
pnpm
```

Do not use npm or yarn unless explicitly instructed.

## Language

Use English for:

- code identifiers,
- docs,
- UI copy,
- API fields,
- error messages.

## Frontend Rules

Use:

```txt
Next.js App Router
TypeScript
Tailwind
shadcn/ui
```

Keep pages simple.

Do not add:

```txt
Redux
MobX
complex state machines
unnecessary animation libraries
large UI frameworks
```

Recommended frontend pages:

```txt
/
 /new
 /fits/[fitId]/frames
 /fits/[fitId]/report
 /compare
```

## Backend Rules

Use FastAPI.

Keep endpoints aligned with `05-api-contract.md`.

Do not create random alternative endpoints.

Use Pydantic models for request and response schemas.

Keep analysis logic separate from API route handlers.

Recommended backend structure:

```txt
backend
  /app
    /api
    /core
    /models
    /services
      video_service.py
      frame_service.py
      pose_service.py
      angle_service.py
      recommendation_service.py
      report_service.py
    main.py
  /uploads
  /models
```

## Analysis Rules

Use MediaPipe for pose detection.

Use deterministic geometry for angle calculation.

Use deterministic rules for recommendations.

Do not use an LLM to generate measurements or biomechanical truth.

Do not train a custom model.

## Manual Frame Selection

The MVP must support manual frame selection.

Do not replace this with full automatic pedal phase detection unless explicitly requested.

Required selected frames:

```txt
bottom
top
stable
```

## Recommendation Rules

Recommendations must be cautious.

Use wording like:

```txt
may indicate
likely
try
record again
starter target range
```

Avoid wording like:

```txt
guaranteed
perfect
professional
medical diagnosis
injury prevention
exact saddle height
```

## Measurement Names

Use these exact names:

```txt
kneeAngleBottom
hipAngleTop
torsoAngle
shoulderAngle
elbowAngle
```

Do not invent alternatives like:

```txt
kneeFlexion
bottomKneeAngle
hipClosure
armAngle
```

unless the docs are updated first.

## API Contract

Follow `05-api-contract.md`.

If implementation needs to differ, update the API contract in the same change.

## Data Model

Follow `06-data-model.md`.

Keep model names stable.

## Testing Rules

Add tests for:

- angle calculation,
- recommendation rules,
- API schema validation,
- frame extraction service where practical.

Use small test fixtures.

Do not require huge video files in automated tests.

## Error Handling

Return structured errors:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  }
}
```

Use error codes from `05-api-contract.md`.

## File Handling

Do not keep all video data in memory.

Use streaming upload where possible.

Validate:

- file type,
- file size,
- file extension.

Store files under fit session directories.

Example:

```txt
uploads/fit_123/source.mp4
uploads/fit_123/frames/frame_001.jpg
uploads/fit_123/overlays/frame_001.jpg
```

## Security Basics

Do not allow arbitrary file paths from the client.

Do not trust uploaded filenames.

Sanitize filenames or generate internal names.

Limit max upload size.

Do not expose local filesystem paths in API responses.

Return URLs or relative paths only.

## UI Behavior

The UI should be simple and functional.

Prioritize:

- clear recording checklist,
- clear upload flow,
- clear frame selection,
- clear report,
- visible warnings.

Do not spend time on marketing sections.

## Performance

For MVP:

- Extract around 20 to 30 candidate frames.
- Do not process every frame of the video.
- Use CPU first.
- Avoid real-time inference.

## Deployment

Local development first.

Do not add Docker, CI, cloud storage, or Postgres unless the current implementation is stable enough to justify it.

## Done Means

A task is done only when:

1. It runs locally.
2. It follows the docs.
3. It has clear error handling.
4. It does not add undocumented scope.
5. It does not break the existing flow.

## Do Not Do

Do not:

- build a mobile app,
- add payments,
- add marketing pages,
- add complex auth,
- add social login,
- add analytics,
- add paid AI APIs,
- rewrite the stack,
- skip manual frame selection,
- hardcode absolute local paths,
- generate confident medical claims,
- claim professional bike fit accuracy.
