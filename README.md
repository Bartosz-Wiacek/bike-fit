# Bike Fit Analyzer

Bike Fit Analyzer is a web-based MVP for checking a cyclist's side-view riding position from an indoor trainer video.

The documented product flow is narrow:

- upload a side-view cycling video,
- extract candidate frames,
- manually select bottom, top, and stable riding-position frames,
- run MediaPipe pose detection,
- calculate basic bike-fit angles,
- generate cautious rule-based recommendations,
- compare a second recording against the first one.

This project does not aim to replace a professional bike fit. It should not provide medical advice, exact saddle-height calculations, paid features, marketing pages, or custom machine-learning models.

## Repository Structure

```txt
frontend/  Next.js (App Router) + React + TypeScript + Tailwind app
backend/   FastAPI app (OpenCV + MediaPipe), file-based JSON storage under backend/data
docs/      Product, architecture, API, data model, and testing rules
```

## Local Development

Required tools:

- Node.js 20+
- pnpm
- Python 3.11+
- Git
- ffmpeg (optional — enables video metadata such as duration/fps/dimensions; frame extraction works without it via OpenCV)

### Backend

From the repository root on macOS or Linux:

First-time setup:

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Start the backend from the repository root:

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

When `backend/.env` contains the R2 production-like configuration, load it
explicitly:

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --env-file .env --reload --port 8000
```

Using `.venv/bin/python` explicitly means the commands do not depend on activating the
virtual environment or having `uvicorn` installed globally. Once the server starts,
verify it at `http://localhost:8000/health`; interactive API docs are available at
`http://localhost:8000/docs`.

Verify the configured private R2 bucket without exposing credentials:

```bash
cd backend
.venv/bin/python -m scripts.check_r2_connection
```

Expected output:

```txt
R2 connection ok: write, read, and delete succeeded.
```

The check creates one uniquely named JSON object, reads it back, and deletes it
immediately.

For production hosting, set the service root directory to `backend` and use:

```bash
uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
```

Use this production build command so the pinned MediaPipe model is present before
the backend starts:

```bash
python -m pip install -r requirements.txt && python scripts/download_mediapipe_model.py
```

The pinned MediaPipe Pose Landmarker Full v1 model is expected at `backend/models/pose_landmarker_full.task`
(see `backend/models/README.md`). Override the location with `MEDIAPIPE_POSE_MODEL_PATH`.

After upgrading from Lite, rerun the model download command and restart the backend.
Open an existing report's **Review frames and reanalyze** link, confirm the three
manual frame selections, and run analysis again. Analysis version `0.3.0` rejects
older pose caches on that explicit analysis request; opening a saved report alone
does not regenerate its measurements. An explicit model-path override is retained,
so update or unset an override pointing to Lite if you want the new default.

Preview the local retention cleanup without deleting files:

```bash
cd backend
.venv/bin/python -m app.commands.cleanup_storage --dry-run
```

Run the cleanup manually or from a daily scheduler:

```bash
cd backend
.venv/bin/python -m app.commands.cleanup_storage
```

By default, raw videos expire after 24 hours and derived media and JSON metadata expire
after 7 days. Override these windows with `RAW_VIDEO_RETENTION_HOURS` and
`DERIVED_DATA_RETENTION_DAYS`.

### Frontend

```bash
cd frontend
cp .env.example .env   # sets NEXT_PUBLIC_API_URL (defaults to http://localhost:8000)
pnpm install
pnpm dev
```

### Checks

```bash
cd backend && .venv/bin/python -m pytest    # backend tests
cd frontend && pnpm typecheck               # frontend type check
cd frontend && pnpm build                   # frontend production build
```

## Documentation

Use `AGENTS.md` and `docs/` as the source of truth before implementing changes.

Start with `docs/README.md` for the recommended reading order.
