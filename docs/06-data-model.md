# Data Model

## Purpose

This document defines the data model for the bike fit analyzer MVP.

The model should stay stable so that frontend, backend, and future AI coding agents do not invent different names for the same concept.

## Naming Rules

Use camelCase in JSON responses.

Use snake_case in Python internals if preferred.

Use consistent domain names:

- FitSession
- VideoAsset
- ExtractedFrame
- SelectedFrames
- PoseResult
- FitMeasurement
- Recommendation
- FitReport

## Entity Overview

```txt
FitSession
  ├── VideoAsset
  ├── ExtractedFrame[]
  ├── SelectedFrames
  ├── PoseResult[]
  ├── FitMeasurement
  ├── Recommendation[]
  └── FitReport
```

## FitSession

Represents one user analysis attempt.

### Fields

```txt
id: string
bikeType: road | triathlon_aero
goal: comfort | balanced | performance
status: created | video_uploaded | frames_extracted | frames_selected | analyzing | completed | failed
notes: string | null
createdAt: datetime
updatedAt: datetime
```

### Example

```json
{
  "id": "fit_123",
  "bikeType": "triathlon_aero",
  "goal": "balanced",
  "status": "completed",
  "notes": "First aero test",
  "createdAt": "2026-05-23T20:00:00Z",
  "updatedAt": "2026-05-23T20:05:00Z"
}
```

## VideoAsset

Represents the uploaded source video.

### Fields

```txt
id: string
fitSessionId: string
originalFilename: string
storagePath: string
mimeType: string
sizeBytes: integer
durationSeconds: float | null
fps: float | null
width: integer | null
height: integer | null
createdAt: datetime
```

### Example

```json
{
  "id": "video_123",
  "fitSessionId": "fit_123",
  "originalFilename": "ride.mp4",
  "storagePath": "uploads/fit_123/ride.mp4",
  "mimeType": "video/mp4",
  "sizeBytes": 52428800,
  "durationSeconds": 28.4,
  "fps": 30,
  "width": 1920,
  "height": 1080,
  "createdAt": "2026-05-23T20:01:00Z"
}
```

## ExtractedFrame

Represents one frame extracted from the uploaded video.

### Fields

```txt
id: string
fitSessionId: string
videoId: string
timestampSeconds: float
imagePath: string
imageUrl: string
width: integer
height: integer
createdAt: datetime
```

### Example

```json
{
  "id": "frame_001",
  "fitSessionId": "fit_123",
  "videoId": "video_123",
  "timestampSeconds": 2.5,
  "imagePath": "uploads/fit_123/frames/frame_001.jpg",
  "imageUrl": "/static/fits/fit_123/frames/frame_001.jpg",
  "width": 1920,
  "height": 1080,
  "createdAt": "2026-05-23T20:02:00Z"
}
```

## SelectedFrames

Represents the user-selected key frames.

### Fields

```txt
fitSessionId: string
bottomFrameId: string
topFrameId: string
stableFrameId: string
createdAt: datetime
updatedAt: datetime
```

### Example

```json
{
  "fitSessionId": "fit_123",
  "bottomFrameId": "frame_007",
  "topFrameId": "frame_014",
  "stableFrameId": "frame_019",
  "createdAt": "2026-05-23T20:03:00Z",
  "updatedAt": "2026-05-23T20:03:00Z"
}
```

## PoseResult

Represents body landmark detection results for one frame.

### Fields

```txt
id: string
fitSessionId: string
frameId: string
frameType: bottom | top | stable
modelName: string
landmarks: PoseLandmark[]
averageConfidence: float
valid: boolean
warnings: string[]
overlayImagePath: string | null
overlayImageUrl: string | null
createdAt: datetime
```

## PoseLandmark

Represents one body landmark.

### Fields

```txt
name: string
x: float
y: float
z: float | null
visibility: float | null
presence: float | null
```

### Coordinate System

For MVP, `x` and `y` can be normalized coordinates between 0 and 1 if returned by MediaPipe.

If pixel coordinates are needed, store additional fields:

```txt
pixelX: float
pixelY: float
```

### Example

```json
{
  "name": "left_knee",
  "x": 0.45,
  "y": 0.62,
  "z": -0.14,
  "visibility": 0.96,
  "presence": 0.98
}
```

## FitMeasurement

Represents calculated angles from selected frames.

### Fields

```txt
id: string
fitSessionId: string
kneeAngleBottom: MeasurementValue
hipAngleTop: MeasurementValue
torsoAngle: MeasurementValue
shoulderAngle: MeasurementValue
elbowAngle: MeasurementValue
createdAt: datetime
```

## MeasurementValue

### Fields

```txt
value: float
unit: degrees
frameId: string
status: below_range | within_range | above_range | informational | invalid
targetMin: float | null
targetMax: float | null
confidence: high | medium | low
```

### Example

```json
{
  "value": 143,
  "unit": "degrees",
  "frameId": "frame_007",
  "status": "within_range",
  "targetMin": 138,
  "targetMax": 150,
  "confidence": "medium"
}
```

## Recommendation

Represents one recommendation shown to the user.

### Fields

```txt
id: string
fitSessionId: string
area: saddle_height | hip_closure | reach | torso_position | elbow_position | recording_quality
severity: info | low | medium | high
message: string
nextAction: string | null
relatedMeasurement: string | null
createdAt: datetime
```

### Example

```json
{
  "id": "rec_001",
  "fitSessionId": "fit_123",
  "area": "saddle_height",
  "severity": "medium",
  "message": "Your knee angle is below the starter target range. Your saddle may be slightly too low.",
  "nextAction": "Raise the saddle by 3 to 5 mm and record again.",
  "relatedMeasurement": "kneeAngleBottom",
  "createdAt": "2026-05-23T20:04:00Z"
}
```

## FitReport

Represents the final report.

### Fields

```txt
id: string
fitSessionId: string
status: completed | failed
summaryStatus: good | needs_adjustment | low_confidence | failed
summaryMessage: string
measurements: FitMeasurement
recommendations: Recommendation[]
warnings: ReportWarning[]
createdAt: datetime
```

## ReportWarning

### Fields

```txt
code: string
message: string
```

### Example

```json
{
  "code": "LOW_ANKLE_CONFIDENCE",
  "message": "Ankle landmark confidence was low in the selected bottom frame. The knee angle may be inaccurate."
}
```

## Storage Strategy

### Local MVP

Use local folders:

```txt
/uploads
  /fit_123
    source.mp4
    /frames
      frame_001.jpg
    /overlays
      frame_001.jpg
    report.json
```

### Later Production

Use object storage:

- Cloudflare R2
- S3
- Supabase Storage

Store only paths or public signed URLs in the database.

The deployed MVP uses private Cloudflare R2. Persistent object keys follow:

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

JSON metadata stores object keys and stable backend media paths. The backend
creates short-lived signed download URLs only when media is requested; signed
URLs are not persisted as durable storage identifiers.

## Database Strategy

### Prototype

Start with JSON files or SQLite if speed matters.

### MVP

Use PostgreSQL.

Recommended providers:

- Supabase
- Neon
- Local Docker Postgres

## Deletion Policy

User videos should be deletable.

For MVP, provide internal function or endpoint to delete all files for a fit session.

Later:

```txt
DELETE /fits/{fitId}
```

should delete:

- database records,
- original video,
- extracted frames,
- overlay images,
- report files.

## Do Not Store

Do not store:

- unnecessary personal data,
- exact location,
- payment data,
- health/injury diagnosis,
- unneeded raw videos forever if not required.

## Versioning

Add analysis versioning early.

Fields to include later:

```txt
analysisVersion: string
modelVersion: string
rulesVersion: string
```

Example:

```json
{
  "analysisVersion": "0.1.0",
  "modelVersion": "mediapipe-pose-landmarker",
  "rulesVersion": "starter-ranges-v1"
}
```
