# API Contract

## Purpose

This document defines the backend API contract between the Next.js frontend and the FastAPI backend.

The API should stay simple during the MVP. Do not add endpoints unless they are needed for the documented user flow.

## Base URL

Local development:

```txt
http://localhost:8000
```

Frontend environment variable:

```txt
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Media fields remain relative URLs under `/static/fits/...`. With local storage,
the backend serves those files directly. With private Cloudflare R2 storage, the
same URLs return a temporary redirect to a short-lived signed R2 URL. Clients
should follow normal HTTP redirects and must not persist the signed destination.

## Resource Overview

Main resources:

- Fit session
- Video
- Extracted frame
- Selected frame
- Analysis report

## Fit Session Statuses

```txt
created
video_uploaded
frames_extracted
frames_selected
analyzing
completed
failed
```

## Error Response Format

All API errors should return this structure:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  }
}
```

Example:

```json
{
  "error": {
    "code": "INVALID_VIDEO",
    "message": "The uploaded file is not a supported video format.",
    "details": {
      "allowedFormats": ["mp4", "mov", "webm"]
    }
  }
}
```

## 1. Create Fit Session

```txt
POST /fits
```

### Request Body

```json
{
  "bikeType": "road",
  "goal": "balanced",
  "notes": "First test ride"
}
```

### Valid Values

`bikeType`:

```txt
road
triathlon_aero
```

`goal`:

```txt
comfort
balanced
performance
```

### Response

```json
{
  "id": "fit_123",
  "bikeType": "road",
  "goal": "balanced",
  "status": "created",
  "createdAt": "2026-05-23T20:00:00Z"
}
```

## 2. Upload Video

```txt
POST /fits/{fitId}/video
```

### Request

Multipart form data:

```txt
file: video file
```

### Accepted Formats

```txt
mp4
mov
webm
```

### Response

```json
{
  "fitId": "fit_123",
  "video": {
    "id": "video_123",
    "filename": "ride.mp4",
    "durationSeconds": 28.4,
    "fps": 30,
    "width": 1920,
    "height": 1080
  },
  "status": "video_uploaded"
}
```

## 3. Extract Candidate Frames

```txt
POST /fits/{fitId}/extract-frames
```

### Request Body

```json
{
  "frameCount": 24
}
```

### Response

```json
{
  "fitId": "fit_123",
  "status": "frames_extracted",
  "frames": [
    {
      "id": "frame_001",
      "timestampSeconds": 2.5,
      "imageUrl": "/static/fits/fit_123/frames/frame_001.jpg"
    },
    {
      "id": "frame_002",
      "timestampSeconds": 3.5,
      "imageUrl": "/static/fits/fit_123/frames/frame_002.jpg"
    }
  ]
}
```

## 4. Save Selected Frames

```txt
POST /fits/{fitId}/selected-frames
```

### Request Body

```json
{
  "bottomFrameId": "frame_007",
  "topFrameId": "frame_014",
  "stableFrameId": "frame_019"
}
```

### Response

```json
{
  "fitId": "fit_123",
  "status": "frames_selected",
  "selectedFrames": {
    "bottom": "frame_007",
    "top": "frame_014",
    "stable": "frame_019"
  }
}
```

## 5. Run Analysis

```txt
POST /fits/{fitId}/analyze
```

### Request Body

```json
{}
```

### Response

```json
{
  "fitId": "fit_123",
  "status": "completed",
  "reportId": "report_123"
}
```

## 6. Get Fit Session

```txt
GET /fits/{fitId}
```

### Response

```json
{
  "id": "fit_123",
  "bikeType": "triathlon_aero",
  "goal": "balanced",
  "status": "completed",
  "createdAt": "2026-05-23T20:00:00Z",
  "video": {
    "id": "video_123",
    "filename": "ride.mp4",
    "durationSeconds": 28.4,
    "fps": 30,
    "width": 1920,
    "height": 1080
  },
  "selectedFrames": {
    "bottom": "frame_007",
    "top": "frame_014",
    "stable": "frame_019"
  },
  "frames": [
    {
      "id": "frame_001",
      "timestampSeconds": 2.5,
      "imageUrl": "/static/fits/fit_123/frames/frame_001.jpg"
    }
  ]
}
```

Once candidate frames have been extracted, this response also includes a `frames`
array (each with `id`, `timestampSeconds`, and `imageUrl`). The frame-selection
screen uses it to render the thumbnails. The field is omitted when no frames exist yet.

## 7. Get Report

```txt
GET /fits/{fitId}/report
```

### Response

```json
{
  "fitId": "fit_123",
  "bikeType": "triathlon_aero",
  "goal": "balanced",
  "summary": {
    "status": "needs_adjustment",
    "message": "Your saddle may be slightly too low based on the selected bottom pedal frame."
  },
  "measurements": {
    "kneeAngleBottom": {
      "value": 134,
      "unit": "degrees",
      "targetRange": {
        "min": 138,
        "max": 150
      },
      "status": "below_range"
    },
    "hipAngleTop": {
      "value": 49,
      "unit": "degrees",
      "targetRange": {
        "min": 45,
        "max": 65
      },
      "status": "within_range"
    },
    "torsoAngle": {
      "value": 21,
      "unit": "degrees",
      "status": "informational"
    },
    "shoulderAngle": {
      "value": 88,
      "unit": "degrees",
      "status": "within_range"
    },
    "elbowAngle": {
      "value": 97,
      "unit": "degrees",
      "status": "within_range"
    }
  },
  "recommendations": [
    {
      "area": "saddle_height",
      "severity": "medium",
      "message": "Your knee angle is below the starter target range. Try raising the saddle by 3 to 5 mm, then record again.",
      "nextAction": "Raise saddle by 3 to 5 mm and repeat analysis."
    }
  ],
  "warnings": [
    {
      "code": "STARTER_RANGES",
      "message": "Target ranges are starter MVP values and should be validated before relying on them."
    }
  ],
  "frames": {
    "bottom": {
      "frameId": "frame_007",
      "imageUrl": "/static/fits/fit_123/frames/frame_007.jpg",
      "overlayImageUrl": "/static/fits/fit_123/overlays/frame_007.jpg"
    },
    "top": {
      "frameId": "frame_014",
      "imageUrl": "/static/fits/fit_123/frames/frame_014.jpg",
      "overlayImageUrl": "/static/fits/fit_123/overlays/frame_014.jpg"
    },
    "stable": {
      "frameId": "frame_019",
      "imageUrl": "/static/fits/fit_123/frames/frame_019.jpg",
      "overlayImageUrl": "/static/fits/fit_123/overlays/frame_019.jpg"
    }
  }
}
```

## 8. Compare Two Sessions

```txt
GET /fits/compare?beforeFitId={beforeFitId}&afterFitId={afterFitId}
```

### Response

```json
{
  "beforeFitId": "fit_123",
  "afterFitId": "fit_456",
  "differences": {
    "kneeAngleBottom": {
      "before": 134,
      "after": 143,
      "change": 9,
      "unit": "degrees"
    },
    "hipAngleTop": {
      "before": 49,
      "after": 52,
      "change": 3,
      "unit": "degrees"
    }
  },
  "summary": "The second recording moved the knee angle closer to the starter target range."
}
```

Notes on the current implementation:

- `differences` contains measurements present in both reports whose status is not
  `invalid` on either side and with at least medium confidence on both sides. Invalid values (including numeric failure sentinels)
  are omitted before subtraction; valid zero-degree values remain comparable.
  If all five measurements qualify in both reports, all five appear here (the
  example above is abbreviated). If none are comparable, the existing structured
  `REPORT_INCOMPLETE` error is returned with HTTP 400.
- `summary` is a generic count of how many shared measurements changed, for example
  `"The second recording changed 2 shared measurements."`, rather than per-measurement prose.

## Common Error Codes

```txt
FIT_NOT_FOUND
VIDEO_NOT_FOUND
INVALID_VIDEO
VIDEO_TOO_LARGE
VIDEO_TOO_LONG
FRAMES_NOT_EXTRACTED
SELECTED_FRAMES_MISSING
POSE_DETECTION_FAILED
LOW_LANDMARK_CONFIDENCE
ANALYSIS_FAILED
REPORT_NOT_FOUND
```

## Request and report safeguards

Uploads require a multipart body with Content-Length (411 if missing), a supported
extension, matching container family, and readable metadata. The default caps are
200 MiB and 30 seconds. Dimensions are limited to 8192 per axis and 16,777,216
pixels total, with a frame rate up to 480 fps. Returned filenames are generic.
Session notes accept up to 2,000 characters.

A new video, frame extraction, selection or analysis invalidates the previous
report. An absent or older engine version also yields `REPORT_NOT_FOUND` (404).
Run analysis again before reading or comparing. A completed attempt with failed
measurements still has a report explaining the failure.
