# Architecture And Tech Stack

## 1. Architecture Overview

The project should be built as a web application with a separate frontend and backend.

The frontend handles:

- user interface
- setup instructions
- video upload
- frame selection
- report display
- before and after comparison

The backend handles:

- video storage
- frame extraction
- pose estimation
- angle calculation
- recommendation generation
- persistence of analysis results

The first version should run pose estimation on the backend because Python, OpenCV, ffmpeg, and MediaPipe are easier to combine and debug there.

## 2. High Level Flow

```txt
User uploads side view video
        ↓
Frontend sends video to backend
        ↓
Backend stores original video
        ↓
Backend extracts candidate frames
        ↓
Frontend displays candidate frames
        ↓
User manually selects key frames
        ↓
Backend runs pose estimation on selected frames
        ↓
Backend calculates body angles
        ↓
Backend applies rule based recommendations
        ↓
Frontend displays report and overlay
        ↓
User optionally uploads another video for comparison
```

## 3. Proposed Tech Stack

## Frontend

### Core

- Next.js App Router
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- pnpm

### Useful frontend libraries

- react-dropzone for video upload
- react-hook-form for forms
- zod for validation
- react-konva or SVG for overlays
- tanstack/react-query for API state
- zustand if lightweight client state is needed

### Frontend responsibilities

- display recording instructions
- validate basic upload constraints
- upload video to backend
- show extracted candidate frames
- let user select bottom, top, and stable frames
- display skeleton overlay
- display calculated measurements
- display recommendations
- display before and after comparison

## Backend

### Core

- Python
- FastAPI
- Pydantic
- OpenCV
- ffmpeg
- MediaPipe Pose Landmarker
- NumPy

### Data and jobs

- PostgreSQL
- SQLAlchemy or Prisma
- Redis
- RQ or Celery for background jobs in later versions

### Backend responsibilities

- receive uploaded video
- store video
- extract frames
- run pose estimation
- store detected landmarks
- calculate angles
- generate recommendations
- expose analysis results through API
- manage fit sessions and comparisons

## AI And Computer Vision

### Model

Use MediaPipe Pose Landmarker as the first pose estimation model.

Reasons:

- pre trained model
- no custom training required
- free to run locally
- works with images and video
- provides useful body landmarks
- easy to prototype with Python

### What the model does

The model detects body landmarks such as:

- shoulder
- elbow
- wrist
- hip
- knee
- ankle

### What the model does not do

The model does not understand bike fitting.

It only returns body landmarks. The app must calculate angles and apply fitting rules using normal code.

## 4. Infrastructure

## MVP local development

Local development can use:

- Next.js dev server
- FastAPI dev server
- local file storage
- local PostgreSQL through Docker
- local Redis if background jobs are used

## Production like MVP

Suggested simple deployment:

- Frontend: Vercel
- Backend: Render, Fly.io, Railway, or a small VPS
- Database: Supabase Postgres or Neon
- Storage: Cloudflare R2, AWS S3, or Supabase Storage

## 5. Storage Strategy

## Local MVP

Store files locally:

```txt
/uploads
  /videos
  /frames
  /overlays
```

This is enough for development.

## Production

Use object storage:

- original uploaded videos
- extracted frames
- overlay images

Recommended option for a low cost hobby project:

- Cloudflare R2

Other valid options:

- AWS S3
- Supabase Storage

## 6. Database Model

## User

```txt
id
email
created_at
```

For the earliest prototype, auth can be skipped and sessions can be anonymous.

## BikeFitSession

```txt
id
user_id
bike_type
fit_goal
status
created_at
updated_at
```

Possible bike types:

```txt
road
triathlon_aero
```

Possible fit goals:

```txt
comfort
balanced
performance
```

## Video

```txt
id
session_id
original_path
duration_seconds
fps
width
height
created_at
```

## Frame

```txt
id
session_id
video_id
timestamp_seconds
image_path
overlay_path
frame_type
created_at
```

Possible frame types:

```txt
candidate
bottom_pedal_position
top_pedal_position
stable_position
```

## PoseResult

```txt
id
frame_id
landmarks_json
confidence_score
created_at
```

## FitMeasurement

```txt
id
session_id
knee_angle_bottom
hip_angle_top
torso_angle
shoulder_angle
elbow_angle
created_at
```

## Recommendation

```txt
id
session_id
area
severity
message
created_at
```

Possible recommendation areas:

```txt
saddle_height
hip_angle
reach
cockpit
aero_position
recording_quality
```

Possible severities:

```txt
info
low
medium
high
```

## 7. API Design

## Create session

```txt
POST /api/fits
```

Request body:

```json
{
  "bikeType": "triathlon_aero",
  "fitGoal": "balanced"
}
```

Response:

```json
{
  "fitId": "fit_123"
}
```

## Upload video

```txt
POST /api/fits/{fitId}/video
```

Request:

```txt
multipart/form-data
video: file
```

Response:

```json
{
  "videoId": "video_123",
  "status": "uploaded"
}
```

## Extract candidate frames

```txt
POST /api/fits/{fitId}/frames/extract
```

Response:

```json
{
  "frames": [
    {
      "frameId": "frame_1",
      "timestamp": 3.2,
      "imageUrl": "/frames/frame_1.jpg"
    }
  ]
}
```

## Select key frames

```txt
POST /api/fits/{fitId}/frames/select
```

Request body:

```json
{
  "bottomFrameId": "frame_1",
  "topFrameId": "frame_7",
  "stableFrameId": "frame_12"
}
```

## Run analysis

```txt
POST /api/fits/{fitId}/analyze
```

Response:

```json
{
  "status": "completed"
}
```

## Get report

```txt
GET /api/fits/{fitId}
```

Response:

```json
{
  "fitId": "fit_123",
  "measurements": {
    "kneeAngleBottom": 143,
    "hipAngleTop": 51,
    "torsoAngle": 24,
    "shoulderAngle": 88,
    "elbowAngle": 96
  },
  "recommendations": [
    {
      "area": "saddle_height",
      "severity": "low",
      "message": "Your knee angle looks close to the expected range. No major saddle height issue detected."
    }
  ]
}
```

## 8. Angle Calculation

Angles are calculated from three points.

For example, knee angle:

```txt
hip → knee → ankle
```

The angle is calculated at the middle point.

Example utility function:

```ts
type Point = {
  x: number
  y: number
}

export function calculateAngle(a: Point, b: Point, c: Point): number {
  const ab = { x: a.x - b.x, y: a.y - b.y }
  const cb = { x: c.x - b.x, y: c.y - b.y }

  const dot = ab.x * cb.x + ab.y * cb.y
  const magAB = Math.sqrt(ab.x ** 2 + ab.y ** 2)
  const magCB = Math.sqrt(cb.x ** 2 + cb.y ** 2)

  const cosine = dot / (magAB * magCB)
  const clamped = Math.max(-1, Math.min(1, cosine))

  return Math.round((Math.acos(clamped) * 180) / Math.PI)
}
```

The backend can implement this in Python first. The frontend may also use a TypeScript version for display or client side validation.

## 9. Recommendation Engine

The recommendation engine should be rule based in the MVP.

Example structure:

```json
{
  "road": {
    "kneeAngleBottom": { "min": 138, "max": 150 },
    "hipAngleTop": { "min": 50, "max": 70 },
    "elbowAngle": { "min": 80, "max": 110 }
  },
  "triathlon_aero": {
    "kneeAngleBottom": { "min": 138, "max": 150 },
    "hipAngleTop": { "min": 45, "max": 65 },
    "elbowAngle": { "min": 80, "max": 110 }
  }
}
```

These values should be treated as initial placeholders. They should be reviewed and adjusted after testing.

## 10. Background Jobs

For the earliest MVP, analysis can run synchronously.

Later, video processing should move to background jobs.

Suggested flow:

```txt
Upload video
        ↓
Create processing job
        ↓
Return job id
        ↓
Frontend polls job status
        ↓
Report appears when completed
```

This avoids timeouts when files become larger.

## 11. Security And Privacy

The app should treat videos as sensitive user data.

Minimum requirements:

- limit upload size
- validate file type
- delete failed uploads
- allow user to delete analysis and video
- do not expose public file URLs without access control
- avoid storing videos longer than needed
- show a clear disclaimer before upload

For personal hobby use, this can be simple. If the app becomes public, privacy needs more attention.

## 12. What Requires External Accounts Or API Keys

The core MVP does not require paid AI APIs.

Potential accounts needed only for deployment:

- Vercel account for frontend deployment
- Render, Fly.io, Railway, or VPS account for backend deployment
- Supabase or Neon account for PostgreSQL
- Cloudflare account if using R2 storage
- Sentry account if error tracking is added
- Resend or similar email provider only if email login or notifications are added

No OpenAI API key is required for the core bike fit analysis.
No paid computer vision API is required for the MVP.
