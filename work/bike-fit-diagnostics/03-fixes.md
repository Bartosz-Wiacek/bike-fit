# Repair ledger

## 2026-11-02 — D13: exclude invalid measurements before comparison arithmetic

Source checkout: `34aa8f9` (`test: reproduce bike-fit diagnostics and record baseline`).
The working tree was clean before this repair. Read the current AGENTS.md and
required docs 04, 05, 06, 07, 09 and 10, together with stages 01/02.

### Selection, cause and change

D13 is the unequivocal arithmetic defect explicitly identified as ready for
repair in stage 02. Other potentially higher-impact findings require separate
geometry, provenance or recommendation-policy work. This entry addresses only
D13's invalid-measurement arithmetic, not all comparison eligibility policies.

`ReportService` correctly marks a missing-ankle knee as `value=0/status=invalid`.
`_measurement_differences` previously checked only that both objects existed,
then subtracted their numeric values. Thus a failure sentinel became an apparent
0→145°, +145° change. Invalid nonzero computed values had the same consumer bug.
The comparison now omits a measurement if either status is `invalid`, before
subtraction and before the generic changed-count summary. Other shared values
remain comparable, including legitimate zero-degree torso measurements. If no
shared valid measurement remains, the existing HTTP 400 `REPORT_INCOMPLETE`
path is used. Response fields, measurement names and endpoints are unchanged.

Files changed:

- `backend/app/api/fits.py`: status gate at the arithmetic consumer.
- `backend/tests/test_fits_api.py`: 24 regression cases covering generated
  missing-ankle reports in either position, all five measurements, invalid
  zero/nonzero values on either side, persisted reports without rewriting,
  no shared valid measurements, valid zero, signed/rounded deltas and summary.
- `work/bike-fit-diagnostics/test_reproduction.py`: remove only D13's strict
  expected-failure marker; keep its original assertion.
- `work/bike-fit-diagnostics/reproduction_cases.py`: record the now-absent D13
  difference as null instead of crashing on a missing dictionary key. Preserve
  the original `baseline-synthetic.json` byte-for-byte.
- `docs/05-api-contract.md`: describe omission and the existing empty-result
  error, preserving the response structure.
- `work/bike-fit-diagnostics/.gitignore`: allow this appended repair ledger;
  private artifacts remain ignored.
- `work/bike-fit-diagnostics/03-fixes.md`: this entry.

### Before/after evidence and checks

Before any production edit, ran:

```sh
backend/.venv/bin/python -m pytest -q --runxfail work/bike-fit-diagnostics/test_reproduction.py -k invalid_measurement_excluded
```

Result: **1 failed, 34 deselected**. The original assertion failed because
`kneeAngleBottom` was still present in differences. The generated before report
had an invalid knee and the after report had a valid 145° knee.

Used the existing reverse-engineer-anything skill and connected REA provider,
without setup, diagnostics, package installation or client configuration changes.
REA launched owned headless Chrome and made an explicitly declared same-origin
GET request through the page's fetch to the real FastAPI `/fits/compare` route.
An isolated loopback server used synthetic reports saved **before** the repair;
the corrected server reloaded the same files. Existing local application servers
and personal sessions were left untouched.

- Before Evidence ID:
  `ev_48b960b404ce713d928cb62c28970e7e7f1e4486ea8f0fd44fe5734f17d675c2`.
  HTTP 200, knee `{before: 0, after: 145, change: 145}`, five differences,
  summary says one shared measurement changed.
- After Evidence ID:
  `ev_7611978b80208e157332917503754c84a9b4a0e324c9ccd8ec55ec678537dbf3`.
  HTTP 200, knee omitted, four unchanged valid differences, summary says the
  shared measurement values are the same.

Both captures completed for the requested network/page-error scope, no dropped
records or page errors, and `terminated-owned-process` cleanup. They are
**REA-initiated API interactions, not a replay of clicking the compare UI**.
Captured response bodies are Playwright API bytes, not a claim of wire capture
or request-initiator stacks; REA did not observe Python internals. The canonical
bundle is private at `baseline-private/d13-fix/rea-evidence.json`.

After the edit, ran:

```sh
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib PYTHONPATH=backend backend/.venv/bin/python -m pytest -q backend/tests work/bike-fit-diagnostics/test_reproduction.py
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/reproduction_cases.py --http
```

Results: **150 passed, 11 xfailed**; all original 102 backend tests and the D13
reproducer pass. The 11 remaining strict xfails describe other known defects and
were not relaxed or fixed. Synthetic HTTP smoke: 200, D13 knee null (omitted).
Its output is separate at `baseline-private/d13-fix/synthetic-after.json`.
No frontend code changed, so no frontend typecheck/build was required.
`git diff --check` passed. Reviewed the full tracked diff and new ledger; no
unrelated edits, dependency changes, private media, raw rider coordinates,
credentials or source-video paths are included in the proposed change.

### Real recording control: identical images and method

Reused the exact saved 1080×1920 JPEG bytes from stage 02, not re-encoded images
or different pedal positions: bottom source index 457 (7.6142714885s), top 76
(1.2662683438s), stable 534 (8.8972012579s). Same triathlon/aero, balanced,
MediaPipe Lite model, IMAGE mode, CPU delegate and session-wide left side.
Ran three fresh real inferences before and three after, without pose-cache reuse.
Image SHA-256 identities and all 33 raw landmark outputs per image were identical;
maximum x/y/z/visibility/presence delta was 0. Selected generic points matched
exactly. All three before/after annotated JPEG pairs were byte-identical, and the
bottom overlay was visually inspected. Recommendations, warnings, confidence
and summary also matched after excluding creation timestamps.

| Measurement | Before | After | Comparison delta |
|---|---:|---:|---:|
| kneeAngleBottom | 123.7° | 123.7° | 0° |
| hipAngleTop | 34.7° | 34.7° | 0° |
| torsoAngle | 27.2° | 27.2° | 0° |
| shoulderAngle | 92.4° | 92.4° | 0° |
| elbowAngle | 117.6° | 117.6° | 0° |

Existing outputs remain: raise saddle 3–5 mm, review hip/cockpit position,
check reach/arm support, and informational torso interpretation. These are
observed outputs, not endorsed fitting advice. Private per-joint pixel tables,
all angles/actions and before/after overlay previews are in
`baseline-private/d13-fix/comparison.md`; raw outputs are in
`before-recording.json` and `after-recording.json` in that directory. Copies of
the temporary probe scripts are retained there. No personal data is added to Git.

### Existing sessions, cache and limits

Comparison results are computed on every request rather than stored. Previously
saved reports already contain the status needed by this fix, so the filter also
protects old sessions without rewriting their files. Regression tests verify the
stored JSON stays byte-identical after comparison. No pose, angle or report
calculation changed: no ANALYSIS_VERSION bump, report migration, model-cache
invalidation or new cache mechanism is needed; there is no old/new comparison
cache to mix. An already-open browser result needs another Compare request to
refresh. Existing running backend processes need the corrected code loaded.

The real recording has no invalid measurements and therefore did **not**
reproduce D13. It is a same-frame real-image regression control; the defect itself
was reproduced and fixed with synthetic missing-ankle reports and real HTTP.
There is no second post-adjustment recording, manual anatomical ground truth or
new evidence of detection/fitting accuracy. Whole-report failure/staleness,
context compatibility, low-confidence advice and other independent findings
remain separate work. No biomechanical thresholds, goals, warnings, MediaPipe,
manual roles or skeleton coordinates were changed. Nothing was pushed, no PR
was created, and nothing was deployed.

Host limitation: sandboxed loopback binding was denied. The isolated HTTP and
real-model checks ran with host execution access. An initial temporary recording
probe rejected extra diagnostic metadata in the strict ExtractedFrame schema;
the probe was corrected to select schema fields before either completed run.
No production code was changed to accommodate that probe issue.

## 2026-11-02 — D05: replace the Lite default after same-image localization failure

Source checkout: `4e55b9494b56d8bdc10146529f14b50f384fe656`, with this repair
applied in the working tree. This is a bounded detector improvement for the
retained user case, not resolution of every diagnostic finding or validation of
all fitting advice.

### Cause and change

Fresh comparison on identical retained JPEG bytes reproduces Lite's incorrect
near-leg knee placement despite high visibility. On the original selected bottom
frame, its knee point lies toward the overlapping/far-leg area; the Full overlay
places it on the visible near knee. This is a qualitative visual assessment, not
an independent anatomical annotation or a quantified localization-error study.
The official pretrained MediaPipe Full v1 bundle improves this case without
changing the angle formulas, thresholds, selected side or manually selected
frames. No custom model, video tracking, automatic phase selection or external
analysis API was introduced.

The default model and build downloader now use Full v1, pinned to the official
versioned URL and SHA-256
`5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1`.
Analysis version is now `0.3.0`; explicit analysis rejects the old `0.2.0` pose
cache even when frame IDs match. The report links back to the existing manual
frame-selection flow so users can explicitly reanalyze saved reports. Opening a
saved report alone still returns its saved result; it does not regenerate it.

Production/setup changes: `pose_service.py`, `analysis_service.py`, pinned-model
download script, model README, `.env.example`, root README, docs 07/08, and the
report page's reanalysis link. Tests cover runtime/build model-path agreement,
explicit/environment override precedence and rejection of old Lite caches.
The baseline harness now labels the actual configured model rather than always
calling it Lite. Existing explicit model-path overrides remain supported and
must be updated/unset separately if they still point to Lite. Model binaries
remain ignored and are downloaded during build, not application runtime.

### Same-frame before and after

Unchanged input: one previously retained video; bottom source frame 457 at
7.614271 s, top 76 at 1.266268 s, stable 534 at 8.897201 s; 1080×1920 JPEGs;
triathlon/aero, balanced, session-wide left side, IMAGE mode, CPU delegate.

| Measurement | Lite before | Full after |
|---|---:|---:|
| Knee at bottom |123.7°|143.8°|
| Hip at top |34.7°|40.2°|
| Torso |27.2°|27.3°|
| Shoulder (hip–shoulder–elbow) |92.4°|88.3°|
| Elbow |117.6°|105.3°|

The saddle-height and elbow-adjustment cards disappear because the new detected
points put those measurements within the **unchanged** starter ranges. The
closed-hip recommendation remains: 40.2° is below the aero lower bound of 45°.
The torso card remains informational. This is not a claim that all angles are
ideal, that the reference service is ground truth, or that this advice has been
endorsed by a fitter. The shoulder convention remains the documented local
hip–shoulder–elbow definition, independent of MyVeloFit's public wrist definition.

### Real detector checks

Private artifacts: `repair-private/model-comparison.json` and overlays, plus
`baseline-private/20261102T191154331537Z/`. The comparison used 13 unique saved
frames (the nine baseline/neighbor frames, two previously identified difficult
frames, two alternate candidates), independently with both Lite and Full: 26
actual detector calls. The Full baseline then made 27 fresh calls through the
real own-API harness: three exact triplet repetitions plus six single-role
neighbor substitutions. No cache hit is counted as fresh inference.

All three Full exact repeats have identical raw landmarks and report values;
raw maximum delta and angle spread are 0. One-frame neighbors retain left and
produce knee 145.3/143.8/143.1° versus Lite 112.2/123.7/120.0°. The largest knee
change from the exact selection decreases from 11.5° to 1.5°; the largest stable
elbow change decreases from 7.3° to 1.0°. These are measured sensitivities, not
anatomical-error bounds. A harder dense-frame pair still changes knee by 13.4°
under Full; broader robustness is not established. A black portrait input passed
to actual Full returns no landmarks and `POSE_DETECTION_FAILED`.

For these 13 inputs on this Mac, median detector-call time, including per-call
landmarker construction, was 0.195s Lite versus 0.225s Full. This is an indicative
local cost, not a deployment benchmark. No image/video is included in the Git
change. There is still only one rider/video, no independent manual point set,
and no calibrated angle MAE or professional fitting validation.

### Checks, upgrade and residual issues

Backend plus diagnostic suite: **153 passed, 11 xfailed**. Existing strict xfails
remain for D01, D08, D11, D12 and D14 malformed-geometry cases; none were relaxed.
Frontend `pnpm typecheck` and production `pnpm build` pass. Build output was
isolated from the running development app's `.next` directory.

REA runtime Evidence:
`ev_24d145f82ca1a37be09297994bcf0985c7c8eb1fc0d9ef67ba6d47fc63cb133a`.
An owned browser opened an isolated saved Lite report, verified knee 123.7°,
clicked the new reanalysis link, retained the three manual selections, clicked
Analyze, and verified knee 143.8° and elbow 105.3°. All seven steps completed;
78 retained events, zero dropped events/page errors, complete for the requested
scope, and owned browser terminated. Network request/response bodies and header
values were not captured. The corresponding API returned HTTP 200 for selection
and analysis; server instrumentation logged exactly three fresh Full calls, and
saved pose records are version `0.3.0`. Together these establish that old Lite
points were not reused. They do not expose Python internals through REA.

The isolated server used the real application/services, copies of three existing
JPEGs, saved actual Lite points, and local-only source-video metadata. It did not
exercise another upload. Private canonical selected REA records, screenshot and
server logs are under `repair-private/`; original user sessions were not changed.
Two preliminary harness failures are retained separately: an ambiguous numeric
selector (`ev_4b1e86095c9551b4cf9fe0c96e3ada233320009937de12b14ca1d3bc5ced3f41`)
and missing video metadata in the seeded test fixture
(`ev_44a62097ea5e0b9ef93cc27f89fa6caf5b82ba7fcc51b1ae95e02600809fce1b`).
An earlier fixture setup also passed selection IDs instead of the save-request
type and stopped before server startup. All were corrected in the diagnostic
harness without changing production validation or counting them as passes.

On upgrade, run `python scripts/download_mediapipe_model.py` from backend,
restart it, then use **Review frames and reanalyze**. Old user reports and sessions
are not silently rewritten. D11 report staleness and D12 same-version input/model
fingerprinting remain separate issues; the version bump handles this particular
default-model transition, not all future provenance changes. This repair does
not suppress all low-confidence advice or solve sparse manual phase coverage.

The code is intended for publication on the existing diagnostic branch; pushing
it does not itself establish a deployment or update a running backend process.
