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
frontend/  Next.js app, not scaffolded yet
backend/   FastAPI app, not scaffolded yet
docs/      Product, architecture, API, data model, and testing rules
```

## Local Development

The app is not scaffolded yet. The current repository state is a documentation-first skeleton.

Expected tools for later implementation:

- Node.js 20+
- pnpm
- Python 3.11+
- ffmpeg
- Git

Do not install dependencies or scaffold the frontend/backend until that work is explicitly started.

## Documentation

Use `AGENTS.md` and `docs/` as the source of truth before implementing changes.

Start with `docs/README.md` for the recommended reading order.
