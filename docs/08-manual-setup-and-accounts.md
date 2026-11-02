# Manual Setup And Accounts

## Purpose

This document lists the manual setup required outside code.

The MVP should avoid paid APIs and unnecessary accounts.

## Core MVP External Services

For the local MVP, no paid external AI API is required.

Core analysis uses:

```txt
MediaPipe Pose Landmarker
```

This can run locally.

## Required Local Tools

Install these locally:

```txt
Node.js
pnpm
Python
ffmpeg
Git
```

Recommended versions:

```txt
Node.js: 20+
pnpm: latest stable
Python: 3.11+
ffmpeg: latest stable
```

## Required Manual Steps

## 1. Create GitHub Repository

Create a repository for the project.

Suggested structure:

```txt
bike-fit-analyzer
  /apps
    /web
    /api
  /docs
  /packages
```

Alternative simpler structure:

```txt
bike-fit-analyzer
  /frontend
  /backend
  /docs
```

Recommended for MVP:

```txt
frontend
backend
docs
```

Do not over-engineer the monorepo unless it actually helps.

## 2. Choose Project Name

Working names:

```txt
Bike Fit Analyzer
SideFit
VeloPose
BikeFit Lab
```

For now, a boring name is fine.

Use:

```txt
Bike Fit Analyzer
```

until the app works.

## 3. Create Environment Files

Frontend:

```txt
frontend/.env.local
```

Backend:

```txt
backend/.env
```

Create committed examples:

```txt
frontend/.env.example
backend/.env.example
```

## 4. Frontend Environment Variables

```txt
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 5. Backend Environment Variables

Local MVP:

```txt
APP_ENV=local
UPLOAD_DIR=./uploads
MAX_VIDEO_SIZE_MB=200
ALLOWED_VIDEO_EXTENSIONS=mp4,mov,webm
```

If using Postgres:

```txt
DATABASE_URL=postgresql://user:password@localhost:5432/bike_fit
```

If using object storage later:

```txt
STORAGE_PROVIDER=s3
STORAGE_BUCKET_NAME=
STORAGE_ACCESS_KEY_ID=
STORAGE_SECRET_ACCESS_KEY=
STORAGE_REGION=
STORAGE_ENDPOINT_URL=
SIGNED_URL_TTL_SECONDS=900
```

For Cloudflare R2, use `STORAGE_REGION=auto`. `STORAGE_ENDPOINT_URL` must be the
account-level S3 endpoint without the bucket name suffix. Keep the bucket private
and give the API token object read/write access only to the selected bucket.

## 6. Install ffmpeg

macOS:

```txt
brew install ffmpeg
```

Windows:

```txt
Install ffmpeg manually or through chocolatey.
```

Linux:

```txt
sudo apt install ffmpeg
```

## 7. Prepare Test Videos

Record at least 3 test videos:

```txt
test-good-side-view.mp4
test-bad-angle.mp4
test-low-light.mp4
```

Recommended test setup:

- Camera from side.
- Camera at saddle or hip height.
- 2 to 3 meters away.
- Full body and full bike visible.
- 20 to 30 seconds.
- Stable cadence.
- Normal cycling shoes.
- Road or aero position.

## 8. Download Or Configure MediaPipe Model

Use MediaPipe Pose Landmarker.

Store model files in:

```txt
backend/models
```

or download them at runtime.

Recommended MVP approach:

```txt
Keep model setup documented and deterministic.
Avoid hidden downloads in production code.
```

From the `backend` directory, download or verify the pinned Pose Landmarker Full
v1 model:

```bash
python scripts/download_mediapipe_model.py
```

The deployment build command must run this script after installing Python
dependencies. The application runtime must not download the model.

## 9. Optional: Create Local Postgres

Use Docker Compose if using Postgres locally.

Manual step:

```txt
Create database bike_fit.
```

For the first prototype, JSON/local file storage is acceptable.

For a cleaner MVP, use Postgres.

## 10. Optional: Create Supabase Or Neon Account

Needed only if deploying with managed Postgres.

Supabase:

```txt
Create project
Copy DATABASE_URL
Add it to backend env
```

Neon:

```txt
Create project
Copy DATABASE_URL
Add it to backend env
```

Not required for local-only MVP.

## 11. Optional: Create Vercel Project

Needed only for deploying frontend.

Manual steps:

1. Create Vercel project.
2. Connect GitHub repo.
3. Set root directory to frontend.
4. Add environment variable:

```txt
NEXT_PUBLIC_API_URL=https://your-backend-url
```

## 12. Optional: Create Backend Hosting

Possible providers:

```txt
Render
Fly.io
Railway
VPS
```

Manual steps:

1. Create backend service.
2. Add env variables.
3. Configure persistent storage or external object storage.
4. Expose API URL.
5. Update frontend `NEXT_PUBLIC_API_URL`.

## 13. Optional: Create Object Storage

Needed only if uploaded videos should survive backend restarts.

Options:

```txt
Cloudflare R2
AWS S3
Supabase Storage
```

Manual steps:

1. Create bucket.
2. Create access keys.
3. Add env variables.
4. Configure upload/delete logic.

## 14. Optional: Domain

Not needed for MVP.

Set up later only if sharing publicly.

## API Keys Needed

For local MVP:

```txt
No external API keys required.
```

For deployed MVP with managed services:

```txt
DATABASE_URL
STORAGE_ACCESS_KEY_ID
STORAGE_SECRET_ACCESS_KEY
STORAGE_BUCKET_NAME
NEXT_PUBLIC_API_URL
```

## Manual Validation Checklist

Before coding advanced features, confirm manually:

```txt
MediaPipe can detect hip, knee, ankle from your test video.
Overlay images look correct.
Angle calculation produces plausible results.
Video upload works locally.
Extracted frames are readable.
```

## Things Not To Set Up Yet

Do not set up these for MVP:

```txt
Stripe
Auth0
Firebase Auth
Analytics
Marketing automation
Email campaigns
Paid AI APIs
Mobile app stores
```

This project does not need that yet. Adding it early would be ceremony disguised as progress.
