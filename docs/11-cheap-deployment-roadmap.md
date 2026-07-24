# Cheap Deployment Roadmap

## Purpose

This document describes the cheapest practical path to deploy the MVP with a public link so other people can use it.

The goal is not a polished commercial launch. The goal is a public MVP deployment that keeps costs low while respecting the MVP scope and the privacy risks of uploaded cycling videos.

## Current Project Constraints

- The frontend is a Next.js app in `frontend`.
- The backend is a FastAPI app in `backend`.
- The backend currently stores fit session JSON, uploaded videos, extracted frames, and overlays on local disk. This must change before a public deployment.
- The backend uses ffmpeg, OpenCV, and MediaPipe, so it needs a real Python runtime. It should not be deployed as a serverless function.
- The MVP has no auth, payments, analytics, marketing pages, paid APIs, or custom ML training.

## Recommended Cheapest Path

Use this path first:

```txt
Frontend: Vercel Hobby
Backend: Railway Hobby or Render Starter for public use; free tier only for smoke testing
Persistent storage: Cloudflare R2 from day one
Session/report metadata: Cloudflare R2 JSON from day one
Domain: free provider subdomains at first
Database: no external database at first
Temporary local files: allowed only during request processing, deleted immediately
```

Why this path:

- It keeps the frontend free and easy.
- It avoids adding Postgres before the app needs it.
- It avoids paid APIs.
- It keeps deployment complexity lower than a VPS.
- It removes the main public-launch risk of losing user media when the backend restarts.
- It makes the remaining main risk visible early: backend CPU/RAM for MediaPipe and ffmpeg.

Important limitation: a fully public video-processing app is unlikely to be reliably free. The frontend and R2 usage can stay free at low volume, but the backend may need a small paid instance because MediaPipe, OpenCV, and ffmpeg are CPU/RAM-heavy.

## Phase 0: Public Launch Decisions

| Task | Type | Notes |
| --- | --- | --- |
| Confirm public launch | Manual | Assumption for this roadmap: public link from day one. |
| Decide whether people may upload videos with visible faces | Manual | Recommended: allow it technically, but tell users to crop/angle the camera so face visibility is minimized. |
| Decide maximum retention window | Manual | Recommended: delete raw videos after analysis or within 24 hours, and delete reports/frames after 7 days. |
| Decide support channel | Manual | Cheapest: one email address or GitHub issue form. Do not add in-app support yet. |
| Decide whether to accept backend cost | Manual | Realistic minimum for public use is likely around the lowest paid backend tier. |

Done when:

- You have a clear retention rule to put in policy text and code later.
- You accept that the backend may not be fully free if the public link is used by real users.

## Phase 1: Add Minimum Legal And Privacy Surface

| Task | Type | Notes |
| --- | --- | --- |
| Add a basic privacy policy page or static markdown page | Code | Explain uploaded videos, extracted frames, pose landmarks, reports, storage period, hosting providers, and deletion requests. |
| Add a basic terms/disclaimer page | Code | State that results are informational, not medical advice, not professional bike fitting, and not injury diagnosis. |
| Add a required pre-upload checkbox | Code | User confirms they own the video or have permission, understand the disclaimer, and accept processing of the uploaded video. |
| Add contact email to privacy/terms text | Manual | Use an email you are willing to monitor. |
| Avoid children in the MVP | Code + Manual | Add copy saying the app is not intended for minors. Do not build parental consent flows for MVP. |

Done when:

- A user sees the privacy/disclaimer content before uploading.
- Upload is blocked until the user confirms the checkbox.

## Phase 2: Prepare Backend For Deployment

| Task | Type | Notes |
| --- | --- | --- |
| Add backend environment variable support for CORS origins | Code | Current CORS allows only localhost. Add something like `ALLOWED_ORIGINS=https://your-frontend.vercel.app`. |
| Add backend environment variables for upload limits | Code | Keep local defaults for dev, but production storage must use R2. |
| Add file size and duration limits if not already complete | Code | Protect cost and CPU. Recommended beta limit: 100-200 MB and 20-30 seconds. |
| Add cleanup command or scheduled job | Code | Deletes R2 raw videos, frames, overlays, and JSON older than the retention window. Do not expose it publicly as an endpoint. |
| Add production start command documentation | Code | Example: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. |
| Verify MediaPipe model handling | Manual + Code | Make sure model files are present in `backend/models` or downloaded deterministically during build. |
| Add temporary-file cleanup | Code | OpenCV/MediaPipe may need local temp files while processing. They must be deleted after upload/analysis. |

Done when:

- Backend can run locally with production-like env vars.
- Backend accepts frontend requests from the deployed frontend origin.
- No production data depends on backend local disk.
- Old R2 objects can be deleted automatically or with a simple manual command.

## Phase 3: Add Cloudflare R2 Storage

| Task | Type | Notes |
| --- | --- | --- |
| Create Cloudflare account | Manual | Use R2 for uploaded videos, extracted frames, overlays, and JSON metadata. |
| Create private R2 bucket | Manual | Do not make the bucket publicly listable. |
| Create R2 API token/access keys | Manual | Use least-privilege access for this bucket where possible. |
| Add lifecycle rules | Manual | Delete temporary/raw objects according to the retention rule. |
| Add S3-compatible client dependency | Code | Use the R2 S3-compatible API from the FastAPI backend. |
| Replace persistent local `uploads` storage with R2 | Code | Store source video, frames, and overlays in R2. |
| Replace persistent local `data` JSON storage with R2 | Code | Store session/report JSON under `fits/{fitId}/...`. This avoids adding Postgres for MVP. |
| Use temp files only for processing | Code | Download/upload through temp files when OpenCV/MediaPipe require paths; delete temp files immediately. |
| Return signed media URLs or proxy media through backend | Code | Keep `imageUrl` and `overlayImageUrl` compatible with the current API shape. |

Recommended R2 object layout:

```txt
fits/{fitId}/source/video.{ext}
fits/{fitId}/frames/frame_001.jpg
fits/{fitId}/overlays/bottom.jpg
fits/{fitId}/metadata/session.json
fits/{fitId}/metadata/extracted_frames.json
fits/{fitId}/metadata/selected_frames.json
fits/{fitId}/metadata/pose_results.json
fits/{fitId}/metadata/report.json
```

Done when:

- Restarting the backend does not delete sessions, videos, frames, or reports.
- Reports can be loaded using only `fitId` and R2-backed metadata.
- Frame and overlay URLs work from the deployed frontend.

Implementation validation:

```bash
cd backend
.venv/bin/python -m scripts.check_r2_connection
```

Expected output:

```txt
R2 connection ok: write, read, and delete succeeded.
```

Start the local backend with the R2 variables from `backend/.env` using
`--env-file .env`. In R2 mode, `/static/fits/...` remains compatible with the API
contract and redirects to a short-lived signed URL; the bucket stays private.

## Phase 4: Deploy Backend

| Task | Type | Notes |
| --- | --- | --- |
| Create a Render or Railway account | Manual | For public use, prefer Railway Hobby or Render Starter over free tiers. Check current pricing before choosing. |
| Create backend service from the GitHub repo | Manual | Set root directory to `backend`. |
| Set build command | Manual | Usually `pip install -r requirements.txt`. |
| Set start command | Manual | `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. |
| Add required system dependency for ffmpeg | Code + Manual | Platform-specific. If buildpacks are not enough, add a Dockerfile for backend. |
| Add env vars | Manual | Include R2 credentials, max upload size, allowed origins, app env, signed URL TTL, and any model path. |
| Open `/health` after deploy | Manual | Must return `{"status":"ok"}`. |
| Test one full upload with a small video | Manual | Watch logs for memory, CPU, timeout, and file path issues. |

Recommended backend choice for public use:

- Smoke test only: Render Free or Railway Free trial.
- Public MVP: Railway Hobby or Render Starter.
- Avoid serverless-only hosting for backend because video processing and MediaPipe are not a good fit.

Done when:

- Public backend URL exists.
- `/health` works.
- A small video can be processed end to end from local frontend.
- Data survives backend redeploy/restart because it is in R2.

## Phase 5: Deploy Frontend

| Task | Type | Notes |
| --- | --- | --- |
| Create a Vercel account | Manual | Vercel Hobby is the simplest path for the Next.js frontend. |
| Import the GitHub repo | Manual | Set root directory to `frontend`. |
| Set install command | Manual | `pnpm install`. |
| Set build command | Manual | `pnpm build`. |
| Set environment variable | Manual | `NEXT_PUBLIC_API_URL=https://your-backend-host`. |
| Deploy frontend | Manual | Use the generated Vercel URL first. Do not buy a domain yet. |
| Update backend allowed origin | Manual | Add the Vercel URL to backend CORS env vars and redeploy backend. |
| Run browser smoke test | Manual | Create session, upload video, extract frames, select frames, analyze, view report. |

Done when:

- The Vercel URL can complete the full MVP flow against the deployed backend.

## Phase 6: Add Metadata Database Later Only If Needed

| Task | Type | Notes |
| --- | --- | --- |
| Keep R2 JSON metadata for MVP | Code | This is enough while users access reports by known `fitId`. |
| Add Neon or Supabase Postgres later | Code + Manual | Do this when you need listing sessions, auth, accounts, admin tools, or analytics-free operational dashboards. |
| Add migrations only when DB is introduced | Code | Avoid SQLAlchemy/Alembic until the MVP actually needs relational queries. |

Done when:

- You have not added database complexity before it is needed.
- There is a clear upgrade path when R2 JSON metadata becomes limiting.

## Phase 7: Add Basic Production Guardrails

| Task | Type | Notes |
| --- | --- | --- |
| Set hard upload limits at frontend and backend | Code | Prevent accidental huge uploads. |
| Restrict allowed video extensions and MIME types | Code | Keep to `mp4`, `mov`, and `webm` per API contract. |
| Add request timeout expectations to UI | Code | Video analysis may take time on cheap hosts. Show clear progress and failure states. |
| Add backend logging without personal data | Code | Log fit ID, status, timings, and error codes. Do not log notes, filenames, full paths, or media URLs. |
| Add rate limiting if abuse appears | Code + Manual | Cheapest first step: platform-level limits or simple backend middleware. |
| Add a manual deletion process | Manual + Code | At minimum, support deletion by fit ID/email request. Better: add a non-public admin script that deletes the R2 prefix. |
| Disable analytics and marketing scripts | Manual + Code | Keeps privacy and cost simpler. |

Done when:

- The app is harder to abuse.
- Costs are bounded.
- Logs do not leak uploaded media details.

## Phase 8: Validation Before Sharing Link

| Task | Type | Notes |
| --- | --- | --- |
| Run frontend build | Manual | `cd frontend && pnpm build`. |
| Run frontend typecheck | Manual | `cd frontend && pnpm typecheck`. |
| Run backend tests | Manual | `cd backend && pytest`. |
| Run backend locally with production-like env vars | Manual | Confirm CORS and upload paths work. |
| Run deployed smoke test | Manual | Use a small real video and complete the whole flow. |
| Restart/redeploy backend and reload report | Manual | Confirms no production data depends on backend local disk. |
| Test failed upload paths | Manual | Invalid type, oversized file, missing selected frames. |
| Test deletion/cleanup | Manual | Confirm old data can be removed. |

Done when:

- Local checks pass.
- Deployed app completes a real MVP flow.
- You know how to delete a user's data.

## Phase 9: Cost Control Checklist

| Task | Type | Notes |
| --- | --- | --- |
| Keep Vercel on Hobby while this is a personal/non-commercial MVP | Manual | Upgrade only if usage or terms require it. |
| Use provider subdomains first | Manual | Avoid domain cost until the app proves useful. |
| Use the lowest reliable backend tier | Manual | Free tier is okay for smoke tests. Public use will likely need a small paid instance. |
| Add spending limits/alerts where the provider supports them | Manual | Especially important before sharing publicly. |
| Keep retention short | Code + Manual | Storage is cheap, but privacy risk grows with time. |
| Avoid Postgres until R2 JSON metadata becomes painful | Code | Current access pattern can survive without DB because reports are loaded by `fitId`. |
| Avoid paid APIs entirely | Code | Keep MediaPipe local as documented. |

Done when:

- You know the maximum monthly spend before sharing the app.
- You have alerts or a manual monitoring routine.

## Suggested Order Of Work

1. `Code` - Add CORS env var support and production env handling.
2. `Code` - Add privacy policy, disclaimer, and required upload confirmation.
3. `Code + Manual` - Add Cloudflare R2 for persistent media and JSON metadata.
4. `Code` - Ensure backend uses only temporary local files and deletes them after processing.
5. `Manual` - Deploy backend to Render/Railway and verify `/health`.
6. `Manual` - Deploy frontend to Vercel with `NEXT_PUBLIC_API_URL`.
7. `Manual` - Run one complete deployed smoke test.
8. `Manual` - Redeploy/restart backend and confirm the same report still loads from R2.
9. `Code` - Add cleanup script and short retention.

## Cheapest Hosting Notes Checked On 2026-07-07

- Vercel pricing lists Hobby at `$0/mo` and includes automatic CI/CD, CDN, HTTPS, and limited included usage: https://vercel.com/pricing
- Render pricing lists Hobby workspace at `$0/mo + compute`, free static sites, a free web service instance, and paid starter web service instances: https://render.com/pricing
- Railway pricing lists a Free tier with a 30-day trial and then a low monthly floor, plus a Hobby plan with included usage credits: https://railway.com/pricing
- Cloudflare R2 pricing lists 10 GB-month storage, 1 million Class A operations, 10 million Class B operations, and free egress in the standard free tier: https://developers.cloudflare.com/r2/pricing/
- Neon pricing lists a free Postgres tier, but this roadmap avoids adding a database until the MVP needs relational queries: https://neon.com/pricing

Always re-check pricing before launch because hosting free tiers change often.

## Open Questions

- Do you want to buy a custom domain now, or use free provider URLs until the MVP is validated?
- Do you want uploaded raw videos deleted immediately after analysis, or kept for up to 24 hours for debugging failed reports?
- Do you prefer R2-only metadata for the cheapest MVP, or do you want to pay the complexity cost of adding Postgres now?
