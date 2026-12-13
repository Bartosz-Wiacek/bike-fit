# Bike Fit Analyzer

Review a cycling position from a short side-view video. Choose three frames, inspect the detected joints on the original images, and compare angles across two recordings.

**Next.js · React · TypeScript · FastAPI · OpenCV · MediaPipe**

![Bike Fit Analyzer home screen with the recording workflow](docs/screenshots/home.png)

## From a video to a report

1. Record a steady side view of the entire rider and bike on an indoor trainer. Choose road or triathlon/aero and upload an MP4, MOV or WebM. The default limits are 200 MiB and 30 seconds.
2. OpenCV samples up to 24 frames in the UI. Enlarge any candidate and select the bottom and top of the pedal stroke plus a representative riding posture.
3. MediaPipe Pose Landmarker Full runs on the CPU for those three images. The backend chooses one body side across the session and draws overlays so you can check joint placement.
4. Review the report and its warnings. Save the private fit ID to compare with a second recording under similar conditions. The comparison shows the signed difference in degrees for each eligible angle.

<details>
<summary>Recording checklist and upload form</summary>

![New analysis page with recording tips and an empty upload form](docs/screenshots/upload.png)

</details>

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

The [API routes](backend/app/api/fits.py) coordinate storage, extraction and analysis. The frontend consumes the [typed API client](frontend/lib/api.ts). The detector supplies landmarks. All angle calculations and recommendations are deterministic Python functions.

| Selected frame | Measurement | Geometry |
| --- | --- | --- |
| Bottom | Knee | Hip → knee → ankle |
| Top | Hip | Shoulder → hip → knee |
| Stable | Torso | Hip to shoulder relative to horizontal |
| Stable | Shoulder | Hip → shoulder → elbow |
| Stable | Elbow | Shoulder → elbow → wrist |

### Engineering decisions

- **Preserve image geometry.** A normalized displacement of 0.1 spans different distances on the two axes of a portrait frame. [Report generation](backend/app/services/report_service.py) scales each axis by its decoded dimension before computing angles. Missing dimensions invalidate the measurement.
- **Keep uncertainty visible.** Each angle uses its weakest required landmark, taking presence into account when available. Low-confidence and failed reports only suggest checking the recording. Comparison skips invalid and low-confidence values on either side while preserving a valid zero.
- **Recompute on demand.** Frame IDs can repeat after extraction. Running analysis again processes the three selected images afresh. Input changes invalidate the session’s report version. Older reports must be regenerated.
- **Keep the model reproducible.** The [download script](backend/scripts/download_mediapipe_model.py) verifies the pinned Full v1 bundle against SHA-256. No account, paid API, custom training or inference service is required.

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
