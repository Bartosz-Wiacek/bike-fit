# Reproduction and baseline (stage 02, before repairs)

Date: 2026-11-02, Europe/Warsaw. Source commit:
`e9ffa4852e11be2befb89798fec6cee0a076dc20`.

This stage adds diagnostics only. Production code, fitting thresholds, dependency
declarations, existing tests and API contracts are unchanged. The initial working
tree was clean. Read together with [01-diagnosis.md](01-diagnosis.md); finding
identifiers below preserve that report's meanings. A reproduced application
output is not anatomical ground truth or a recommendation to adjust this bike.

## Reproduction commands and test accounting

Run from the repository root using the existing Python environment and installed
frontend packages. No paid API, downloaded replacement model, custom model or
REA installation is needed.

```sh
# Existing backend suite; baseline before adding tests: 102 passed.
cd backend
PYTHONPATH=. .venv/bin/python -m pytest -q
cd ..

# Existing suite plus the new synthetic geometry/rule/service checks.
PYTHONPATH=backend backend/.venv/bin/python -m pytest -q -rx backend/tests work/bike-fit-diagnostics/test_reproduction.py

# Execute the same assertions without the expected-failure wrappers.
# Expected exit code 1 at this stage: 12 failed, 23 passed.
backend/.venv/bin/python -m pytest -q --runxfail work/bike-fit-diagnostics/test_reproduction.py

# Safe-to-publish synthetic baseline, including actual loopback HTTP calls.
backend/.venv/bin/python work/bike-fit-diagnostics/reproduction_cases.py --http > work/bike-fit-diagnostics/baseline-synthetic.json

# Private recording: use the local source path; nothing is uploaded externally.
backend/.venv/bin/python work/bike-fit-diagnostics/recording_baseline.py /absolute/path/to/recording.mov

cd frontend
pnpm exec tsc --noEmit --incremental false
```

Combined result: **125 passed, 12 xfailed**. The new file alone has **23 passed,
12 xfailed**. Every xfail is strict, executes the assertion, and names its finding.
An unexpected pass fails the normal test run. No test is skipped or has its
assertion relaxed. Running `--runxfail` exposes all 12 defects as actual failing
assertions. They are **expected failures introduced as evidence in stage 02**,
not previously failing tests: the original 102 tests pass. TypeScript checking
also passes. Local logs: `reproduction-combined-tests.log` and
`reproduction-runxfail.log` (ignored).

The HTTP diagnostics own an ephemeral loopback listener and temporary storage;
they close that listener and restore service globals. They do not write to
existing sessions. This host's sandbox rejects `bind(127.0.0.1, 0)` with
`PermissionError`; HTTP and real-model runs succeeded with host execution access.
The first sandboxed recording attempt wrote identity/JPEGs but no completed
measurement. Use the completed run identified below, not that partial directory.
Matplotlib cache warnings were avoided with `MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib`.

## Level 1: deterministic image geometry

These tests start with explicitly supplied coordinates. **No detector or mock
detector is executed.** The coordinate convention is image x to the right, image
y downward, pixel-space 2D interior angles at the named joint, and an acute
torso angle to the image horizontal. z is not used.

Passing controls cover known 180/90/45-degree angles, duplicate-vertex rejection,
square/16:9/9:16/4:3 scaling, horizontal mirroring and a 90-degree rotation with
the corresponding width/height exchange. Rotating the whole image preserves
interior joint angles; the torso's horizontal reference rotates relative to the
body, so a general torso angle is not expected to be rotation-invariant.
Torso tests cover both riding directions and image-y signs. These are coordinate
transforms, not a claim of complete EXIF/video-codec orientation support.

| Finding | Smallest reproducer and observed result before repair | Expected result and justification | Test selector (`-k`) |
|---|---|---|---|
| **D01** | Pixel hip=(960,0), knee=(960,540), ankle=(1500,1080), encoded as normalized points for 1920×1080. With dimensions: **135.0°, below_range**. Without dimensions or with missing height/zero width: **150.6°, above_range**, high confidence. Negative width is also accepted as usable geometry. | With dimensions, vectors (0,-540) and (540,540) have dot-product cosine -1/√2: 135°. With unknown/invalid dimensions and no image file available for recovery, mark the measurement **invalid**. Independent per-axis normalization is not a Euclidean metric. Recovering dimensions from a real JPEG is another acceptable future implementation, but this minimal case deliberately has no JPEG. Docs07 requires image-coordinate angles; docs10 requires bad input to be handled. | `missing_or_invalid_dimensions` (4 xfails) |
| **D14-N** (refinement of D14) | A=(NaN,0), B=(0,0), C=(1,1) returns **0°**, rather than an error. ±Infinity are likewise accepted by the primitive. Floating-point clamping converts the undefined cosine into a finite endpoint. | Raise the existing handled `InvalidAngleError`. A vector with nonfinite coordinates has no defined angle. This concerns malformed internal numeric input, not a claim that ordinary JSON requests accept NaN or that it caused the recording's report. | `nonfinite_coordinates_rejected` (3 xfails) |
| **D14-B** | Translate every bottom landmark of an in-bounds, 145° synthetic knee by normalized (+2,+2). The report still emits **145°, within_range, high confidence**; its drawing helper clamps these points to an image corner. | Required joints wholly outside the image are invalid for this visible-body measurement. Translation preserves the mathematical angle but cannot make off-image anatomy usable. Docs10 says partial/missing-body input should fail or be invalid. Do not clamp coordinates before measuring to manufacture plausible anatomy. | `out_of_image_required_points` (1 xfail) |

The torso report already rejects a NaN shoulder as invalid. Its positive
`test_nonfinite_torso_cannot_look_informational` is deliberately **not** xfailed;
do not generalize D14-N into a claim that every report field accepts NaN.
Missing ankle and duplicate points are also correctly invalidated, and an invalid
knee does not generate a saddle recommendation. Numeric invalid sentinels need
consumer checks, as D13 below demonstrates.

Two **existing** tests in `backend/tests/test_report_pixel_scaling.py` explicitly
lock in D01: `test_frames_without_dims_fall_back_to_raw_coordinates` expects
150.6°/above_range, and `test_frame_with_partial_dims_falls_back_to_raw` expects
150.6°. They remain untouched. Their expectations describe the defect, not correct
geometry. The independent new invalidity assertions fail before repair, while
`baseline-synthetic.json` preserves the old output. A future repair must explicitly
reconcile those legacy tests, rather than silently changing their expected
numbers during this diagnostic stage.

D01 is not the demonstrated cause of the real recording's result: all selected
JPEGs in the completed baseline have actual 1080×1920 dimensions.

## Level 2: real image → real MediaPipe → landmarks

**Performed, without a mock.** Completed local run:
`baseline-private/20261102T180526205851Z/` (ignored). The script imports the actual
`PoseService`, `AnalysisService`, `ReportService` and FastAPI application. A thin
observer calls `super().detect_landmarks` and records its unmodified output;
it does not supply fixture landmarks. Every analysis is invoked through
`POST /fits/{id}/analyze`, followed by `GET /fits/{id}/report`, on an isolated local
HTTP server. Each invocation clears only its diagnostic session's pose cache,
so repetitions cannot be explained by cached landmark reuse.

Identity retained locally:

- Video: 31,574,000 bytes; SHA-256
  `78501a19ca28a4b9c996924210ecbd914111f276a3057fc939147f05f69d29df`.
- Model: MediaPipe Pose Landmarker Lite; SHA-256
  `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`.
  MediaPipe 0.10.35, IMAGE mode, requested CPU delegate, detection confidence 0.5;
  other options use that version's defaults. Analysis version 0.2.0.
- Python 3.14.2; OpenCV 4.13.0.92; NumPy 2.4.6; macOS arm64. Full package versions,
  model path/hash, source identity and commit are in `identity.json`.
- Source: 954 frames, nominal 60.0188738597 fps. OpenCV rotation metadata=0,
  autorientation=1. Every measured JPEG is upright portrait **1080×1920**.
- Selection: triathlon/aero, balanced, one session-wide **left** side. Raw output
  includes all 33 landmarks, x/y/z, visibility and presence. Selected generic
  landmarks and their scores are separately retained for each role/invocation.

| Role | Original candidate | Source frame index | Timestamp (seconds) |
|---|---|---:|---:|
| bottom | frame_012 | 457 | 7.6142714885 |
| top | frame_002 | 76 | 1.2662683438 |
| stable | frame_014 | 534 | 8.8972012579 |

Timestamps are source-frame-index / nominal OpenCV fps, not a claim of exact
container presentation timestamps or variable-frame-rate accuracy. `frames.json`
stores dimensions, orientation interpretation, source indices and JPEG SHA-256
values. JPEGs are encoded once and reused byte-for-byte for exact repetitions.

### Exact-frame repetitions, separate from neighboring-frame selection

Three complete fresh detections of the same three JPEGs returned identical image
hashes and raw x/y/z/visibility/presence values (**maximum absolute delta=0**).
Every reported angle's spread was **0.0°**. All selection/analyze/report HTTP calls
returned 200. The baseline exactly reproduces the earlier report:

| Measurement | Value | Measurement confidence | Rule classification |
|---|---:|---|---|
| kneeAngleBottom | 123.7° | high | below 138–150° |
| hipAngleTop | 34.7° | medium | below aero 45–65° |
| torsoAngle | 27.2° | high | informational |
| shoulderAngle | 92.4° | high | within 75–105° |
| elbowAngle | 117.6° | high | above 80–110° |

Summary: `needs_adjustment`. Stored actions: raise saddle 3–5 mm, review
hip/cockpit position, check reach/arm support; torso is informational. This is an
observation of the current rule engine, **not an endorsed adjustment**.

Then six separate analyses changed only one role by ±1 original video frame
(about 16.661 ms), keeping the other two roles unchanged:

| Changed role | Source index / timestamp | Affected measurements | Difference from exact baseline |
|---|---|---|---|
| bottom -1 | 456 / 7.5976100629s | knee 112.2° | -11.5° |
| bottom +1 | 458 / 7.6309329140s | knee 120.0° | -3.7° |
| top -1 | 75 / 1.2496069182s | hip 38.3° | +3.6° |
| top +1 | 77 / 1.2829297694s | hip 38.0° | +3.3° |
| stable -1 | 533 / 8.8805398323s | torso 27.2°, shoulder 92.7°, elbow 110.3° | 0.0°, +0.3°, -7.3° |
| stable +1 | 535 / 8.9138626834s | torso 26.8°, shoulder 90.6°, elbow 111.0° | -0.4°, -1.8°, -6.6° |

All other measurements stayed unchanged and every session still selected left.
Minimum knee-joint visibility is 0.834911 on the exact bottom frame, 0.799592 on
bottom -1, and 0.843435 on bottom +1. Visibility is a model score, not calibrated
angular accuracy. This corroborates **D04/D05** image/selection sensitivity,
separately from engine repeatability. It does not prove which frame has the
correct anatomical joint centers or maximum extension. The older dense0194/0196
discontinuity remains evidence in stage 01; that specific pair was not rerun here.

Only **nine unique JPEGs** were decoded for measurement, with **27 actual IMAGE
inferences** across three repeats and six one-role-neighbor selections. This is
a bounded diagnostic probe, not a feature that analyzes every video frame.

`exact-1.json` through `exact-3.json` and the six `neighbor-*.json` files retain raw
detections, selected poses, measurements, confidence, warnings, recommendations
and HTTP status per invocation. `summary.json` separates both experiments.
There are **no supplied manual anatomical annotations** in the inspected
diagnostic artifacts. No ground-truth angular error is computed. Future manual
hip/knee/ankle marks must use the same side, exact JPEG, pixel axes and interior
angle convention before comparing them with these detections. No MyVeloFit raw
points, matching phases or new recording after adjustment were available.

## Level 3: measurements + reliability + context → deterministic rules

Synthetic tests isolate rule behavior from detection. Their in-bounds points are
constructed to yield known angles on square images. They do **not** validate
MediaPipe detection quality. `baseline-synthetic.json` contains only synthetic
outputs, with no private landmarks/session IDs or secrets.

| Finding | Smallest reproducer and result before repair | Expected result and justification | Test selector (`-k`) |
|---|---|---|---|
| **D08** | Known knee=134°, ankle visibility=0.1, other relevant points=0.95. Knee confidence and report summary are low; recommendation severity is softened, but `nextAction` still says **raise saddle 3–5 mm**. | Related next action should request recording/reselection/inspection and withhold the directional bike correction until the measurement is reliable. Docs04's reliability requirement and docs09's cautious recommendations are not fulfilled by changing severity while retaining the concrete correction. No new confidence cutoff is proposed. | `low_confidence_requires_recording_review` (1 xfail) |
| **D11** | Seed a report for bottom001/top002/stable003, then save bottom002/top001/stable003. Save HTTP=200; report HTTP=200 still carries **bottom001** while session carries bottom002. | With no new analysis, the previous report must not be presented as current. The minimal compatible expectation is existing `REPORT_NOT_FOUND`, until reanalysis. This test chooses invalidation; a broader explicit stale-report API design is outside this task. | `reselection_invalidates_report` (1 xfail) |
| **D12** | Store current-version landmarks, attach a replacement VideoAsset and re-extract records with the same frame IDs. Stored poses remain and the cache-match helper returns **true**. | Old content must not remain eligible for reuse. Invalidate downstream poses or validate internal content provenance. Version/ID agreement alone does not establish input identity. The test reloads persisted cached poses after replacement; no full inference is needed to demonstrate this defect. | `replaced_video_invalidates_pose_cache` (1 xfail) |
| **D13** | Before report lacks ankle: knee **0/status=invalid**, summary failed. After report has valid knee **145°**. Difference helper and actual HTTP comparison emit **before=0, after=145, change=145**. HTTP=200. Both sessions are separate synthetic sessions; the after report is current. | The invalid knee must not appear as a degree difference. Its zero is a failure sentinel, not a measured angle. Filtering invalid shared measurements preserves the response structure. Rejecting failed reports is a separate possible eligibility gate; this minimal test targets the arithmetic consumer. | `invalid_measurement_excluded` (1 xfail) |

D08's existing confidence test only checks the downgrade and note, not the
retained action. It remains unchanged and still passes. D11/D12 are independently
reproducible but are not necessary to reproduce the fresh real-video output.
D13 uses synthetic before/after reports, not a second recording of this rider.

For D08, the bucket/severity downgrade is implemented as currently documented.
The exact `nextAction` suppression policy is not spelled out in the specification;
withholding a directional correction is the conservative acceptance criterion
derived here from its reliability requirement. The retained correction is an
observed fact; adopting that precise gate remains a policy clarification for a
future repair. The xfail makes that expectation reviewable instead of presenting
it as an already explicit numerical rule. D13's invalid-sentinel arithmetic does
not depend on that policy decision.

Passing controls confirm the implementation matches docs07 for high-confidence
knee=134/145/156, hip47 below the road range but inside aero's range, and invalid
missing-ankle suppression. **D10 is a specification limitation:** goal metadata
does not alter rules, and shared starter intervals are applied as documented.
This stage neither changes those intervals nor validates their biomechanical
appropriateness. **D03 is another specification limitation:** candidate indices
30,60,…,720 at 30 fps and a modeled 60 rpm all have the same phase; the passing
synthetic alias check is not a measured cadence claim or a request to add
automatic phase detection.

## UI/report confirmation with REA

Used the installed `reverse-engineer-anything` skill and the connected tool's
actual `capture_browser_scenario` contract. No REA setup/reinstallation, native
binary session or provider diagnostics were needed. Existing application servers
were already listening on loopback ports 3000/8000 and were left untouched.
REA launched temporary owned headless Chrome instances, navigated to the existing
diagnostic report, performed explicit waits, and terminated its owned processes.

- **UI-R1**, Evidence
  `ev_e080f11515814e36c2b260ce3eabfb8ad31c4266b876aeb8f146e8668812abe6`:
  report page loaded and `Fit report` was visible. DOM/accessibility show
  123.7/34.7/27.2/92.4/117.6 and the actual recommendations. Capture completeness
  is complete for the requested URL/DOM/accessibility/page-error scope, with no
  page errors. No network capture or backend JSON observation was requested.
- **UI-X1 / D02**, Evidence
  `ev_7e8ff2c5bc8bd47e885ac6865a8e8502c369821bf722bea66f568ee07feaec30`:
  report-ready passed; the desired non-cropping thumbnail DOM check timed out as
  **expected before repair**. Overall capture is incomplete/missing action because
  that assertion failed; process cleanup still completed. This is separate from
  the 12 pytest xfails and from pre-existing failures.

Minimal D02 input: a 1080×1920 portrait frame displayed in the report's existing
16:9 `object-cover` thumbnail. At equal rendered width the box retains only
1080×9/16 = 607.5 of 1920 source rows (**31.64%** of source height). Expected:
the complete frame remains inspectable in the thumbnail through containment or
intrinsic aspect, consistent with clear manual phase/landmark review. CSS does
not change numerical backend geometry. Enlarged preview already uses containment.

Reproduce with `capture_browser_scenario` (existing fit from stage 01; rerunning
`seed-runtime.py` is necessary on a fresh machine). Supply:

```json
{
  "browser": {
    "mode": "launch",
    "executable_path": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  },
  "start_url": {
    "url": "http://127.0.0.1:3000/fits/fit_ff29faaa44e1/report",
    "query": []
  },
  "actions": [
    {
      "action": "wait_for", "step_id": "report-ready", "timeout_ms": 20000,
      "locator": {"kind": "css", "selector": "h1:text-is('Fit report')"},
      "state": "visible"
    },
    {
      "action": "wait_for", "step_id": "D02-expected-full-portrait-thumbnail",
      "timeout_ms": 1500, "state": "visible",
      "locator": {
        "kind": "css",
        "selector": "img[alt='Bottom pedal frame frame_012']:is(.object-contain, :not(.aspect-video))"
      }
    }
  ],
  "capture": {"at_end": ["url", "dom"], "events": ["page-errors"], "after_each_step": []}
}
```

UI-X1 is a deliberately narrow DOM smoke assertion accepting either containment
or removal of the fixed aspect class. It is not a general computed-style or
pixel-diff test; a different CSS implementation would require a visual check.
The report-gallery path was rerun; the candidate-picker path has the same source
classes and prior E3 evidence, but was not actively rerun in this stage.

**D16 is a presentation ambiguity, not an established arithmetic/spec defect.**
UI-R1 confirms a torso numeric label of 27.2° beside fixed illustrative segments
from (34,86) to (112,86)/(74,34), whose illustrated angle is about 52.4°. They are
not the measured skeleton. Clarifying that the diagram is schematic or deriving
it from the value are product options; do not repair angle calculations based on
this illustration. D06/D07 remain score/side-selection limitations: neither
session-wide left nor high visibility independently certifies the near-side
anatomical centers. No new confidence/presence policy is invented here.

Canonical private REA records are in `baseline-private/rea-report.json` and
`baseline-private/rea-ui-expected.json`. Backend numerical evidence instead comes
from the recorded own-API calls, stored poses/reports and tests. No inference is
made that passive REA observation exposes raw Python/JSON values.

## Limits and repair handoff

Confirmed: synthetic geometry defects, reliability-action propagation, stale
report/cache behavior, invalid comparison arithmetic, exact real-video report,
three-repeat stability and bounded neighboring-image sensitivity. Partially
covered: orientation (this file and mathematical transforms), UI (report route
and DOM smoke). **Not validated:** manual anatomical accuracy, ideal fitting
targets, alternate codecs/camera placement, real R2 storage, browser upload,
whole-video extrema, long-term repeatability or a real after-adjustment recording.
Existing mocked frame/R2 tests remain plumbing tests (D15), not detection-quality
validation. No comparison with another app is treated as ground truth.

No private video, source path-bearing full response, image, raw rider landmarks,
session or REA DOM record is added to Git. The folder allowlist admits only the
new reviewed report/scripts and synthetic baseline. Existing local artifacts are
preserved. Source video/model bytes are only read. New private artifacts remain
under the ignored `baseline-private/` directory; the private source video is not
copied into the repository.

**One small confirmed issue ready for repair: D13.** The invalid knee sentinel
must be excluded from `_measurement_differences` before subtraction. Likely repair
files: `backend/app/api/fits.py` and
`backend/tests/test_fits_api.py`; promote the D13 expectation from this diagnostic
file into the normal API/helper regression suite. Keep this synthetic before
0/after145 artifact as the before-repair evidence. No threshold, detector, new
endpoint or full-video analysis is needed. Other eligibility/provenance changes
should remain separate repairs. No production repair was applied in this stage.
