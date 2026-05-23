# Testing And Validation

## Purpose

This document defines how to test and validate the bike fit analyzer MVP.

The goal is not scientific validation yet. The goal is to make sure the MVP works consistently, detects obvious bad input, and produces plausible measurements.

## Test Categories

```txt
1. Unit tests
2. Service tests
3. API tests
4. Manual video tests
5. UI tests
6. End-to-end MVP validation
```

## Unit Tests

## 1. Angle Calculation

Test angle calculation with known points.

### Test Cases

Straight line:

```txt
A = (0, 0)
B = (1, 0)
C = (2, 0)
Expected angle = 180 degrees
```

Right angle:

```txt
A = (1, 0)
B = (0, 0)
C = (0, 1)
Expected angle = 90 degrees
```

Acute angle:

```txt
A = (1, 0)
B = (0, 0)
C = (1, 1)
Expected angle = 45 degrees
```

Invalid points:

```txt
A = B
Expected result = invalid or handled error
```

## 2. Recommendation Rules

Test:

- knee angle below range,
- knee angle within range,
- knee angle above range,
- hip angle below range,
- low confidence warnings,
- missing measurement handling.

Example:

```txt
Input kneeAngleBottom = 134
Expected recommendation area = saddle_height
Expected severity = medium
Expected next action mentions raising saddle by 3 to 5 mm
```

## 3. Status Logic

Test report status:

```txt
all measurements valid and within range -> good
measurement outside range -> needs_adjustment
low confidence landmarks -> low_confidence
pose detection failed -> failed
```

## Service Tests

## 1. Frame Extraction

Given a test video:

- extract 24 frames,
- verify 24 image files exist,
- verify timestamps are increasing,
- verify image dimensions are valid.

## 2. Pose Service

Given a valid test frame:

- run pose detection,
- verify landmarks exist,
- verify average confidence is calculated,
- verify selected side is returned.

## 3. Overlay Service

Given a frame and landmarks:

- create overlay image,
- verify output file exists,
- verify output is readable.

## API Tests

Test these endpoints:

```txt
POST /fits
POST /fits/{fitId}/video
POST /fits/{fitId}/extract-frames
POST /fits/{fitId}/selected-frames
POST /fits/{fitId}/analyze
GET /fits/{fitId}
GET /fits/{fitId}/report
GET /fits/compare
```

## API Error Tests

Test:

```txt
invalid fit id
missing video
unsupported file type
video too large
selected frames missing
pose detection failed
report missing
```

All errors should use the standard format:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  }
}
```

## Manual Test Videos

Prepare these test videos:

## 1. Good Side View

Expected:

- pose detection works,
- landmarks look correct,
- angles are plausible,
- report is generated.

## 2. Camera Too High

Expected:

- app still runs,
- user should be warned manually or through recording checklist,
- measurements may be less reliable.

## 3. Camera Angled From Front

Expected:

- pose detection may work,
- results should be treated as less reliable.

## 4. Low Light

Expected:

- confidence may be lower,
- report should include warning if landmarks are poor.

## 5. Loose Clothing

Expected:

- landmarks may be less stable,
- warning may appear if confidence drops.

## 6. Rider Too Small In Frame

Expected:

- landmarks may be unreliable,
- warning should be shown if possible.

## 7. Partial Body Missing

Expected:

- analysis should fail or mark measurements invalid.

## Manual QA Checklist

For every test video, check:

```txt
Video uploads correctly.
Candidate frames are generated.
Frame thumbnails load.
User can select bottom/top/stable frame.
Selected frames are saved.
Pose landmarks appear on the correct body parts.
Overlay image is readable.
Angles are physically plausible.
Recommendations match measurement status.
Warnings appear when confidence is low.
Report page does not crash.
Before/after comparison works when two reports exist.
```

## Plausible Measurement Ranges

These are not target ranges. They are sanity checks.

```txt
kneeAngleBottom: 90 to 180 degrees
hipAngleTop: 20 to 120 degrees
torsoAngle: 0 to 90 degrees
shoulderAngle: 30 to 160 degrees
elbowAngle: 30 to 180 degrees
```

If values are outside these ranges, mark them suspicious or invalid.

## MVP Acceptance Criteria

The MVP is acceptable when:

1. A valid side-view test video completes the full flow.
2. At least three extracted frames can be selected.
3. Pose detection returns required landmarks.
4. The report displays all five measurements.
5. The overlay image is visible.
6. At least one recommendation is generated when a measurement is outside range.
7. Low-quality input does not crash the app.
8. Bad input returns clear errors.
9. Before/after comparison works for two completed sessions.

## Validation Against Reality

For basic validation, compare app output against manually estimated angles.

Process:

1. Open selected frame in image editing software.
2. Manually mark hip, knee, ankle.
3. Estimate angle using a protractor tool or simple script.
4. Compare with app result.
5. Difference should be reasonable for MVP.

Starter tolerance:

```txt
0 to 5 degrees: good
5 to 10 degrees: acceptable for MVP
10+ degrees: investigate
```

## Test Data Storage

Store small test images in:

```txt
backend/tests/fixtures/images
```

Store only very small sample videos if needed.

Avoid committing large videos to Git.

For larger videos, keep a local folder:

```txt
local-test-videos
```

and add it to `.gitignore`.

## Regression Testing

Whenever changing pose or angle logic, retest:

```txt
good side-view video
low confidence video
before/after comparison
```

## Things Not Worth Testing Yet

Do not spend time testing:

```txt
payments
auth
analytics
marketing pages
mobile layouts
browser-only inference
front-view fitting
cleat fitting
```

They are not part of the MVP.
