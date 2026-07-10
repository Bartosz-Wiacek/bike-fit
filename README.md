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

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The MediaPipe Pose Landmarker model is expected at `backend/models/pose_landmarker_lite.task`
(see `backend/models/README.md`). Override the location with `MEDIAPIPE_POSE_MODEL_PATH`.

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
