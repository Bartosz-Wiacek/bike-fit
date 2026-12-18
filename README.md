# Bike Fit Analyzer

Measure five angles from a side-view cycling video and compare your position across two recordings.

**Next.js · React · TypeScript · FastAPI · OpenCV · MediaPipe**

## Example report

Two frames from the same triathlon recording show how the knee and hip angles are measured at opposite points in the pedal stroke.

| Knee at the bottom · 134.8° | Hip at the top · 41.3° |
| :---: | :---: |
| ![Side view with the hip, knee and ankle connected at the bottom of the pedal stroke](docs/screenshots/fit-bottom.jpg) | ![Side view with the shoulder, hip and knee connected at the top of the pedal stroke](docs/screenshots/fit-top.jpg) |

![Report showing the knee and hip angles below the starter ranges of 138–150° and 45–65° respectively](docs/screenshots/fit-measurements.jpg)

## From a video to a report

1. **Record** a steady side view of the entire rider and bike on an indoor trainer. Choose road or triathlon/aero and upload an MP4, MOV or WebM (up to 200 MiB and 30 seconds by default).
2. **Choose three frames** from up to 24 candidates. Select the bottom and top of the pedal stroke and a stable riding position for torso, shoulder and elbow measurements.
3. **Check the overlays** against the original frames and review the warnings. Keep the fit ID private and use it to compare angles with a second recording under similar conditions.

## Architecture

```mermaid
flowchart LR
    UI[Next.js App Router] -->|Session, video, manual selections| API[FastAPI]
    API --> CV[OpenCV frame sampling]
    CV -->|Candidate images| UI
    API -->|Three selected images| MP[MediaPipe Full]
    MP --> G[Side selection and pixel geometry]
    G --> R[Confidence checks and fit rules]
    R -->|Report and overlays| API
    API <-->|Session data and media| S[(Local files or private S3 storage)]
    API -->|Report or comparison| UI
```

The [typed client](frontend/lib/api.ts) calls [FastAPI routes](backend/app/api/fits.py) for frame extraction and analysis. MediaPipe detects joints on the CPU. Python calculates the angles and applies deterministic fit rules.

| Selected frame | Measurement | Geometry |
| --- | --- | --- |
| Bottom | Knee | Hip → knee → ankle |
| Top | Hip | Shoulder → hip → knee |
| Stable | Torso | Hip to shoulder relative to horizontal |
| Stable | Shoulder | Hip → shoulder → elbow |
| Stable | Elbow | Shoulder → elbow → wrist |

### Engineering decisions

- **Image geometry.** [Report generation](backend/app/services/report_service.py) converts landmarks to pixel coordinates before calculating angles. Missing frame dimensions invalidate the measurement.
- **Confidence.** The weakest required landmark determines each angle’s confidence. Comparisons skip invalid and low-confidence measurements but preserve valid zeros.
- **Reanalysis.** Changing inputs invalidates the report. Each run processes the selected images again, even if frame IDs repeat.
- **Reproducibility.** The [download script](backend/scripts/download_mediapipe_model.py) verifies the pinned Full v1 model against SHA-256. Analysis runs locally without a paid API or custom training.

## Run locally

Use Python 3.12, Node.js 24 and pnpm 10.16.1. Install a recent FFmpeg distribution for `ffprobe` if available. OpenCV provides a metadata fallback. Linux installations may also need the system OpenGL and GLib libraries for OpenCV. Run the following from the repository root in separate terminals.

**API**

```sh
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_mediapipe_model.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check [health](http://127.0.0.1:8000/health) or inspect the [interactive API](http://127.0.0.1:8000/docs).

**Web app**

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev --hostname 127.0.0.1
```

Open [the app](http://127.0.0.1:3000). Both processes work with defaults. For a custom API address, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` before starting or building Next.js. For custom backend settings, copy [backend/.env.example](backend/.env.example) to `backend/.env` and add `--env-file .env` to the Uvicorn command.

## Verification

Run the backend commands in the activated virtual environment. The automated tests use synthetic inputs and storage doubles. They require neither a model download nor cloud credentials.

```sh
# backend/
ruff check app scripts tests
python -m pytest -q
python -m pip check

# frontend/
pnpm lint
pnpm test
pnpm typecheck
pnpm build
pnpm audit
```

[GitHub Actions](.github/workflows/checks.yml) checks Python and TypeScript changes on pull requests and pushes to main. See the [validation guide](docs/10-testing-and-validation.md) for recording conditions and manual checks.

## Privacy and operational limits

- Run on a trusted machine. The API has no user authentication or per-user authorization. Anyone who can reach the server and knows a fit ID can read or change the session. Treat links, IDs, logs and images as private. Keep both services bound to loopback.
- The default backend stores uploads and images in `backend/uploads/` and JSON in `backend/data/`. Original video files can include audio and location metadata. Only generated images are served by the media route. Optional private S3-compatible storage uses temporary signed image URLs.
- Cleanup requires an explicit command or an operator-managed schedule. From `backend/`, run `python -m app.commands.cleanup_storage --dry-run` to preview counts. Omit `--dry-run` to delete eligible files. Defaults are 24 hours for source videos and seven days for derived media and metadata.
- Local JSON storage assumes a single operator. Avoid concurrent edits to the same session. An internet-facing upload service would need access control, resource isolation, rate limits and deployment-specific privacy terms.

## Measurement limits

The report estimates 2D angles from three still images. Camera tilt, occlusion, frame selection and landmark placement can alter results. A high visibility score cannot establish anatomical accuracy. The knee angle is the interior joint angle, so a straight leg reads 180°. Different tools may use different conventions.

The ranges are starting points. Bike type affects hip targets and torso interpretation. The selected goal is recorded as context and does not change the thresholds. No biomechanical accuracy or clinical benefit has been established. Use a qualified fitter for individual advice.

[Scope](docs/04-mvp-scope-and-user-flow.md) · [API contract](docs/05-api-contract.md) · [Data model](docs/06-data-model.md) · [Analysis rules](docs/07-pose-analysis-spec.md)
