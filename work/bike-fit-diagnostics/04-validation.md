# Post-repair engine validation

Date: 2026-11-02 (Europe/Warsaw).

## Verdict and scope

**D13 is verified fixed: invalid measurements no longer enter comparison arithmetic. The user's measurement/recommendation problem is still reproducible on their real recording and is not established as solved.** The repair did not change landmark inference, geometry, frame selection, confidence, or recommendation policy. Do not interpret this validation as approval to adjust the rider's bicycle.

Validated local checkout `0c962d0bf8b51bd31b6eb7e5f169391a5f350e65`, origin `git@github.com:Bartosz-Wiacek/bike-fit.git`. Remote HEAD was not fetched or claimed to match. The working tree was initially clean. Read `AGENTS.md`, docs 04/05/06/07/09/10, and diagnostic stages 01/02/03 plus their relevant scripts and retained results. Applied the requested `reverse-engineer-anything` skill and its runtime guide; delegated independent existing-test/version checks and real-image geometry probes as its broader-investigation workflow directs.

No application source, dependencies, API contract, target ranges, or existing user sessions were changed. Deliverables are this report, its diagnostic ignore-list exception, and diagnostic harness/evidence files. Private media, raw landmarks, sessions, screenshots, and logs remain ignored; referenced private artifacts will not accompany a Git checkout.

## Coverage and sample accounting

- **One original real cycling video**, the same recording used in stages 01–03: 31,574,000 bytes, SHA-256 `78501a19ca28a4b9c996924210ecbd914111f276a3057fc939147f05f69d29df`. No independent second ride or post-adjustment recording was available.
- **Nine distinct source frames** underwent fresh inference: indices 75/76/77, 456/457/458, 533/534/535. The original three selections were bottom 457, top 76, stable 534, corresponding to candidate IDs 012/002/014. Twenty-four candidate thumbnails were extracted and loaded per browser upload; loading those thumbnails is not an accuracy assessment of 24 poses.
- **27 actual MediaPipe IMAGE calls** in the repeat/neighbor experiment; **18 additional real-image calls** on six derived triplets; **6 additional calls** in two fresh browser-upload sessions. The browser's three selected JPEGs were hash-verified equal to the exact-repeat JPEGs. Thus **51 real-image inference calls**, with repeated images and one rider, not 51 independent examples.
- **Three synthetic blank-image inputs**, passed to actual MediaPipe, add 3 empty-detection calls: **54 total actual detector calls** in this validation. Synthetic landmark/rule/API fixtures and counted synthetic analyzers are additional tests, not real inference.
- Six tiny derived single-frame MP4s were generated for orientation work; **three metadata-bearing clips** were evaluated for metadata decoding and production extraction. They derive from the same three real source images and are not new recordings/riders.
- **Zero manually annotated anatomical reference images; zero fitter assessments.** No landmark localization error, angle accuracy MAE, or worst anatomical error can be calculated honestly. No high-camera, front-oblique, loose-clothing, real low-light, or small-rider cohort was tested.

Runtime remains MediaPipe 0.10.35 Pose Landmarker Lite, IMAGE mode, requested CPU delegate, analysis version `0.2.0`; model SHA-256 `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`. Python 3.14.2 satisfies the project's 3.11+ requirement. Current identity details are retained in the new baseline's `identity.json`. Existing installed dependencies were used without installation or upgrade.

## Repair and limitation ledger

“Real material” distinguishes a repair-triggering case from a regression control. Before evidence comes from stages 01/02 or the pre-fix capture cited in stage 03; after evidence below is newly executed on the current checkout.

| Problem | Evidence before | Evidence after | Repair status | Checked on real material | Remaining limit |
|---|---|---|---|---|---|
| D13: invalid sentinel becomes a comparison delta | Stage 02 synthetic missing ankle: invalid knee 0 → valid 145 produced +145°. Stage 03 before REA `ev_48b960b404ce713d928cb62c28970e7e7f1e4486ea8f0fd44fe5734f17d675c2`. | Fresh real HTTP omits knee, retains four valid unchanged measurements; UI also omits knee (R4). All D13 regressions pass. | **Fixed, verified for documented scope.** | Real-video comparison is a regression control only: all five measurements are valid, so it cannot trigger D13. Defect case is synthetic. | Does not establish failed/stale/low-confidence/context-compatible whole-report eligibility. |
| Upload → extraction → manual selection → analysis → overlay/report | Stage 01 explicitly did not exercise browser upload; frames were seeded. | Two fresh browser uploads, 24 candidates each, manual 012/002/014 selections, real inference, report and enlarged overlay (R1/R2); HTTP logs correlate with persisted poses/reports. | **Flow verified locally.** | Yes, one original uploaded twice. | No independent second/post-adjustment recording; this proves plumbing, not fit correctness. |
| D04/D05: repeated versus neighboring frames | Stage 02 exact repeats identical; adjacent-frame knee varied. | Fresh 3 exact runs: all raw points identical; neighbors change knee by up to 11.5° (table below). | **Repeatability passes; sensitivity remains.** | Yes, nine source frames. | No manual joint centers; high visibility is not calibrated localization accuracy. |
| D01: correct pixel aspect versus unsafe dimension fallback | Stage 02 known geometry: with dimensions 135.0°, missing dimensions 150.6°, incorrectly high confidence. | Current strict reproductions still xfail for four invalid/missing dimension cases. Real portrait extraction has correct 1080×1920 dimensions. | **Unfixed fallback; valid-dimension path passes.** | Real dimensions checked; missing-dimension failure is synthetic. | Missing/unreliable dimensions can still produce unjustified specific advice. |
| Equivalent canvas/mirror representation | Prior stages raised point/selection sensitivity, without this transform matrix. | Padding and reflection preserve scene geometry but change actual predictions; mirror knee +13.0°, elbow card disappears (geometry table). | **New sensitivity evidence under D05; no repair claimed.** | Yes, derived versions of three source frames. | Prediction-to-prediction displacement is not anatomical error. Neither output is established correct. |
| Orientation metadata versus physically rotated scene | Original recording had rotation metadata 0 and decoded upright. | Three generated compensated-metadata clips extract upright, with exact expected decoded/encoded-frame equality. Actual CW scene torso 62.9° matches horizontal-reference change. | **Tested metadata path passes.** | Derived clips of real images; original MOV metadata also inspected. | Not all phone/container codecs tested; lossy re-encoding changes pixels/inference. Arbitrary torso rotation invariance is not required. |
| No detection | Documented failed/record-again expectation; earlier mocked/service tests alone do not prove model execution. | Actual MediaPipe on 3 black inputs returns no points; failed report, five invalid values, role warnings, only re-recording advice. | **Failure handling passes for blank inputs.** | No: synthetic blank pixels, real detector. | No real low-light/no-person video cohort. Invalid numeric sentinels still appear in report presentation. |
| D14: missing required points and invalid presentation | Missing ankle invalidates knee and suppresses saddle advice; report/UI carry numeric sentinel. | Regression tests pass; fresh missing-ankle report UI says INVALID/LOW CONFIDENCE but still displays “0 degrees”, a diagram, and “Measured value: 0 degrees”. `validation/invalid-report-ui.txt`. | **Suppression works; presentation remains ambiguous.** | Missing-point case is synthetic. | A badge does not make the displayed zero a measured angle. No claim of real partial-body detection coverage. |
| D08: low visibility retains directional bicycle advice | Stage 02 knee 134°, ankle visibility 0.1 still says raise 3–5 mm. | Same strict expected-failure test remains xfailed on current code; lower severity/warning does not remove nextAction. | **Unfixed.** | No low-visibility real-video trigger in this run. | Report is insufficiently cautious for the affected measurement despite its warning. |
| D11: old report after selection/engine change | Report remained readable with old frame selection/version. | Fresh isolated version probe rejects old pose cache, but GET report does not infer, rewrite, or expose staleness/version. Explicit analyze then recomputes. Selection invalidation test still xfails. | **Unfixed staleness; explicit version-gated reanalysis works.** | Synthetic persisted sessions only; no real old session mutated. | Opening an old report is not evidence it was regenerated by the current engine. |
| D12: cache provenance excludes image/model content | Same frame IDs and version can match after input replacement. | Replacement regression remains xfailed. Real identical-analyze HTTP control adds zero detector calls, proving a cache hit. | **Unfixed content identity; expected cache reuse confirmed.** | Real cache-hit control; replacement defect is synthetic. | Use a fresh session for each recording; model changes need proper provenance/version handling. |
| D14-N/B: nonfinite and out-of-image geometry | NaN angle primitive returns 0; translated off-image points remain plausible. | Three nonfinite and one out-of-bounds strict reproductions still xfail. | **Unfixed.** | Synthetic malformed geometry. | Do not generalize to arbitrary NaN acceptance by JSON endpoints or claim this caused the rider's result. |
| D02/D16: thumbnails and fixed diagrams | Cropped portrait thumbnails; generic diagrams were mistaken for measured anatomy. | Existing layout/source unchanged; actual enlarged overlay inspected in R1/R2. Invalid-value UI readback still uses the generic diagram. | **Unfixed presentation limitations.** | Enlarged real overlay inspected. | Enlarge source/overlay for joint inspection. Generic diagrams are not the detected skeleton. |
| D06/D07/D10: side confidence, presence, rule appropriateness | Side chosen by visibility; presence not used for eligibility; goal does not personalize ranges. | Exact/neighbor runs retain left; mirror selects right as expected under reflection. Source and unchanged tests retain the prior policy. | **Existing limitations; no policy repair.** | One rider/side and transformed images. | No independent near-side identification, calibrated uncertainty, fitter endorsement, or goal-specific fit validation. |

## Actual browser flow and backend correlation

Used the real FastAPI application/services with a new storage root at `validation/runtime/`, backend `127.0.0.1:8104`, and a byte-for-byte frontend source copy served on `127.0.0.1:3104` with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8104`. `validation-server.py` redirects storage/media and wraps `detect_landmarks` only to log a call and image SHA-256 before invoking the original method. It supplies no landmarks and changes no production behavior. The frontend copy reuses existing dependencies and isolates its generated `.next` files. No cloud services were used.

The current REA action vocabulary lacks file-input upload. Existing local Playwright performed file selection, consent checkbox, create/upload, and extraction through the actual UI (`validation/upload.cjs first`, then `second`). REA then performed the declared dropdown selections, analyze button click, report wait, and enlarged overlay click. This is executed UI/network/backend evidence, not code reading labeled end-to-end. It is a composed Playwright/REA flow rather than one uninterrupted REA upload capture.

Fresh sessions:

- `fit_ab5fd2ad5a11`: create/upload/extract/selection/analyze/report all HTTP 200; three real detector calls; all three overlay GETs 200.
- `fit_b4a64ddae2cf`: same sequence, same original file, three additional real detector calls; all overlays 200. Both selected-frame image bytes match the first session and baseline.
- Compare through UI: five differences, all 0°, with summary “The two reports have the same shared measurement values.” Full readback: `validation/real-comparison-ui.txt`. This is two-upload regression control, not before/after bicycle improvement.
- A further identical `POST /fits/fit_ab5fd2ad5a11/analyze` returned 200 with detector count **6 → 6** and the pose JSON byte hash unchanged. That operation reused cache and is not part of fresh-inference repeatability evidence.
- Fresh synthetic missing-ankle/valid sessions `fit_32310f777a7b` / `fit_5ea02feb988f` exercise D13: HTTP 200, four differences, no knee, no +145°; UI readback confirms omission. Synthetic fixtures are labeled separately from actual MediaPipe outputs.

Correlating evidence: `validation/upload-{first,second}.json`, `backend-runtime.log` (including six `diagnosticInference` entries), `runtime/data/{fit_sessions,extracted_frames,pose_results,reports}/`, `runtime-probes.json`, screenshots and UI readback files. The backend state and detector count support attribution; REA does not observe Python internals or supply request initiator stacks. After capture, stopped the owned diagnostic backend, frontend, and Chrome; retained all fresh diagnostic sessions/evidence. The restored ordinary frontend remains available on port 3000; the pre-existing backend was left running.

REA Evidence IDs:

| Reference | Evidence ID | Observation |
|---|---|---|
| R1 | `ev_5fb00f5175ccadac086884d32c9512a9787da011867f8d689a6cacc75457a6b3` | First real session: select bottom/top/stable, analyze, report, open bottom overlay. All actions completed. |
| R2 | `ev_7fa1b994bfbdcabb5ddb88c3b2c65d435e151a1156b9638b8ac9761873d5fe7f` | Second independent upload session, same file and choices; all actions completed. |
| R3 | `ev_b9830f9b32d8f4bbf2bdb46e9a6ba4194a46cd6b0120e020990c994124e5f1f3` | Enter both real-session IDs and click Compare; summary rendered. |
| R4 | `ev_bfa10d13870abfb5ade6caf016cea4075ed689eddedd430c06de0c3c8f84aeda` | Enter synthetic invalid/valid IDs and click Compare; corrected four-measurement result rendered. |

All four captures report **zero dropped events and no observed page errors**, but their overall completeness is **incomplete (`missing_sections: events`)**; do not call them complete network captures. R1/R3 have unavailable large response bodies exceeding the default 65,536-byte retained-body budget. REA also limits shared-context/pre-attach coverage; unavailable/unrequested content does not prove absence. Selected response-body bytes are Playwright API results, not guaranteed wire bytes or guaranteed original-transaction bytes. Each connect capture reports external-browser disconnection, leaving the owned test browser available for subsequent steps. Canonical bundle: `validation/rea-evidence.json`.

Harness/operational failures are retained rather than counted as engine defects: an initial selector was ambiguous and corrected before the completed Compare capture (`ev_48b2082248d9f7306db1cb7d09c38b1995ef5b5b4bc98df6d9c63b83f7450606`). The pre-existing port-3000 dev process returned a missing generated Next chunk after a build used its shared `.next` directory (`ev_0f165466aeaed2ca34a95e94f92b56e5be55e457b7f668ed3f35c194663e21bc`); the isolated frontend build directory avoided this validation-induced interference. Subsequently restarted the identified ordinary frontend with its original `pnpm dev --hostname 127.0.0.1` command and verified HTTP 200 plus the upload form in an owned REA browser: `ev_b1bbc35128eaefa93f767dc2591bb8a0f08a2897c4459c6d91045517fcb06ba6`, complete for its requested URL/page-error scope, owned browser terminated. Backend port 8000 health also returns OK, but that pre-existing process was not used to certify that the repaired code was loaded; restart it before testing the repair on port 8000.

## Real-image repeatability versus neighboring frames

Fresh completed run: `baseline-private/20261102T183233364856Z/`; run log `validation/recording-repeat-host.log`. Each analyzed triplet used the real API and actual MediaPipe; the harness explicitly invalidated only its own fresh session cache before each invocation. Three exact-triplet repeats had identical JPEG hashes and all 33 raw landmarks, including x/y/z/visibility/presence: **maximum absolute raw delta 0**. Selected side was left, all five angle spreads were 0°, and warnings/recommendation/summary content matched after excluding timestamps/IDs.

| Selection | Knee bottom | Hip top | Torso | Shoulder | Elbow |
|---|---:|---:|---:|---:|---:|
| Exact 457 / 76 / 534, each of three fresh runs |123.7°|34.7°|27.2°|92.4°|117.6°|
| Only bottom changed to 456 |112.2°|34.7°|27.2°|92.4°|117.6°|
| Only bottom changed to 458 |120.0°|34.7°|27.2°|92.4°|117.6°|
| Only top changed to 75 |123.7°|38.3°|27.2°|92.4°|117.6°|
| Only top changed to 77 |123.7°|38.0°|27.2°|92.4°|117.6°|
| Only stable changed to 533 |123.7°|34.7°|27.2°|92.7°|110.3°|
| Only stable changed to 535 |123.7°|34.7°|26.8°|90.6°|111.0°|

Neighbor offsets are one original frame, approximately 16.661 ms at nominal 60.0189 fps; timestamps use frame index / nominal fps, not verified presentation timestamps. All selected sides remain left. Largest knee change from baseline: **−11.5°**; largest elbow change: **−7.3°**. Recommendation actions remain the same across these neighbors. Those are input-selection differences, not angle errors against truth. Stages 01/02's phase-sampling concern remains; these selections are retained to reproduce the historical report, not endorsed as optimum bottom/top choices.

The reproduced report still says raise saddle 3–5 mm, review hip/cockpit setup, and check reach/arm support. That matches existing rules, but **matching the engine's thresholds is not validation of the recommendations**. A same-frame manual anatomical reference and justified rules/fitter review are still needed to resolve the disagreement with the rider's expectation.

## Equivalent geometry, mirror, and orientation

Artifacts: `validation/real-geometry.py`, `real-geometry-results.json`, `real-geometry-notes.md`, and private per-case JSON/images under `real-geometry-private/`. These are direct real-service/model experiments, not additional browser E2E runs.

| Variant | Display dimensions | Selected side | Knee | Hip | Torso | Shoulder | Elbow |
|---|---|---|---:|---:|---:|---:|---:|
| PNG control |1080×1920|left|123.7°|36.6°|27.1°|90.4°|112.2°|
| Square black padding |1920×1920|left|118.1°|35.2°|27.0°|90.8°|111.6°|
| Wide black padding |3420×1920|left|116.8°|38.0°|31.4°|89.6°|114.6°|
| Horizontal mirror |1080×1920|right|136.7°|42.1°|27.7°|87.9°|109.6°|
| Scene physically rotated CW 90° |1920×1080|left|124.8°|38.0°|62.9°|90.4°|108.2°|
| Encoded-CW samples + compensating display metadata |1080×1920|left|125.5°|38.2°|26.9°|92.0°|111.6°|

Padding changes the canvas without changing the rider's pixel geometry. Reflection requires inverse x mapping and anatomical label correspondence before comparing points; the mirror's selected right label alone is not a side-selection bug. After inverse transforms, maximum selected-point displacement relative to PNG control was **23.672 px** for square padding, **29.830 px** for wide padding, and **50.236 px** for reflection. Mirror knee differs by +13.0° and elbow crosses the starter interval, removing its adjustment card. These are newly measured sensitivity cases under D05, not manually measured localization errors or proof of which variant is anatomically right. They are candidates for separate annotated investigation; no new independent application defect was established from this matrix.

Do not mix the PNG control with the exact JPEG repeat experiment: PNG was losslessly encoded after OpenCV decoded JPEG. MediaPipe's JPEG decoder differs from OpenCV by up to 3 RGB channel levels on these images (mean absolute per-channel differences about 0.0141). The different PNG-control hip/elbow values are therefore **not identical-input nondeterminism**; the representation/decoder concern merits separate investigation with fixed decoded pixels.

For metadata, generated stored samples are landscape CW-rotated and carry compensating metadata reported by OpenCV as 270°. Autorientation off gives 1920×1080; on gives upright 1080×1920. For all three roles, autoriented decoded pixels exactly equal explicit correction of the stored samples. Production `FrameService.extract_candidate_frames` emits JPEG bytes matching expected upright JPEGs in all three cases. The MP4 encoding is lossy, so differences from the source PNG/JPEG cannot be attributed solely to orientation or required to be zero.

Physically rotating the scene changes the image-horizontal reference: the torso control 27.1° geometrically becomes 62.9° after this CW rotation, matching the actual report. Interior joint angles are mathematically rotation-invariant, while detected joint positions can still change. A blanket torso-invariance assertion for arbitrary image rotation would be incorrect.

## Failure handling and old reports

Actual detector execution on three black portrait inputs returns no detections. Report summary is failed, selectedSide null, all five measurements invalid with numeric sentinel 0, role-specific `POSE_DETECTION_FAILED` warnings, and only a recording-quality recommendation requesting a clearer recording. No saddle/cockpit correction is emitted. This is genuine MediaPipe on synthetic blank pixels, not evidence of performance on real low light.

Missing-ankle, missing/zero/negative dimensions, out-of-image points, NaN/Infinity, and low visibility are exercised by the existing backend/diagnostic tests. They must remain separate from the real-recording claims. Required-point absence suppresses the affected advice. Unreliable dimensions and low visibility still do not safely gate all advice (D01/D08). Report UI warns about invalidity but still calls an invalid zero a measured degree value (D14). The overall report therefore handles some limitations honestly and others inadequately.

Fresh `validation/version-cache-probe.py` / `.json` uses **in-process real route functions with a counted synthetic analyzer**, not HTTP or MediaPipe. It saves a synthetic old-version `0.0.1` pose/report, confirms the `0.2.0` cache check rejects it, then confirms GET report invokes no analyzer, rewrites no stored bytes, and exposes no engine-version/staleness indication. Explicit analysis calls the analyzer once and stores current-version poses; an identical second analysis reuses them. A simulated further version bump again leaves GET unchanged and causes a second analyzer call only on explicit analysis. No original user session was deleted, migrated, or rewritten.

D13 needed no engine-version bump: it changes comparison consumption, not pose/report generation. Its filter protects old stored reports by checking existing `status=invalid` before arithmetic; regression tests verify report files remain byte-identical. This does not repair D11's wider old-report provenance problem.

## Checks and reproducibility

Executed from the repository root unless stated otherwise:

```sh
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib PYTHONPATH=backend backend/.venv/bin/python -m pytest -q -rx backend/tests work/bike-fit-diagnostics/test_reproduction.py
cd frontend && pnpm typecheck
cd frontend && pnpm build
git diff --check
```

Results: **150 passed, 11 xfailed**; typecheck passed; production build passed (Next 15.5.18). Expected failures are D01 ×4, D14-N ×3, D14-B, D08, D11, D12. They are known unresolved bugs, not passes or skipped accuracy validation. Existing tests cover backend services, API schemas/error envelopes, all documented routes, confidence/rule plumbing, storage/media, and D13 regressions. D13 covers invalid zero/nonzero values on either comparison side across all five measurements, missing ankle, persisted-file preservation, no comparable values → structured HTTP 400 `REPORT_INCOMPLETE`, valid zero, signed/rounded changes, and summary counts. Source: `backend/tests/test_fits_api.py`.

Frontend has no dedicated test script in `package.json`; typecheck/build plus the executed UI scenarios are the frontend checks performed. No frontend automated unit suite is claimed. Logs: `validation/backend-tests.log`, `frontend-typecheck.log`, `frontend-build.log`.

Real probes and isolated local HTTP/UI commands:

```sh
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/recording_baseline.py /absolute/path/to/the/local-recording.mov
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/validation/real-geometry.py work/bike-fit-diagnostics/baseline-private/20261102T183233364856Z
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/validation/version-cache-probe.py
ALLOWED_ORIGINS=http://127.0.0.1:3104 MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/validation-server.py
# In validation/ui (isolated frontend source copy with existing node_modules):
NEXT_PUBLIC_API_URL=http://127.0.0.1:8104 pnpm dev --hostname 127.0.0.1 --port 3104
# With the owned test Chrome CDP profile on 127.0.0.1:9224:
node work/bike-fit-diagnostics/validation/upload.cjs first
node work/bike-fit-diagnostics/validation/upload.cjs second
MPLCONFIGDIR=/private/tmp/bike-fit-matplotlib backend/.venv/bin/python work/bike-fit-diagnostics/validation/runtime-probes.py
node work/bike-fit-diagnostics/validation/ui-readback.cjs
```

The recording placeholder above denotes the same local recording used in stages 01–03; its identity and actual path are retained privately. The scripts with fixed fit IDs describe this retained run, not a generic ready-made clean-install test. REA scenario parameters are retained in the canonical bundle. Loopback binding/model/browser execution needed host access after the sandbox's bind denial; no REA setup, client configuration, or unrelated software installation was performed. Geometry-harness correction details are in `real-geometry-notes.md`; failed setup/serialization attempts are not counted as completed inference repetitions.

Relevant production anchors: `backend/app/api/fits.py:169` (analysis/cache), `:231` (comparison), `:269` (invalid filter), `:338` (cache identity); `backend/app/services/analysis_service.py:14` (version), `:85` (session side); `pose_service.py:122` (real IMAGE inference); `report_service.py:555` (visibility-derived measurement confidence); `frontend/app/fits/[fitId]/report/page.tsx:204` (numeric rendering); `frontend/app/compare/page.tsx:130` (difference rows). Source inspection supports mechanisms; runtime evidence above supports observed behavior.

## What can be tested personally now

The ordinary frontend was restored and smoke-checked on port 3000. Restart the ordinary local backend to ensure current code is loaded. Use a **new session per video**, inspect enlarged source/overlay markers, manually choose phases, record the three selected timestamps, then analyze. Uploading, extraction, manual role selection, overlays, report display, and raw-degree comparison can meaningfully be exercised. The D13 invalid-angle arithmetic repair is ready for this use.

Do not treat another Analyze click on unchanged selections as fresh inference; it normally uses cache. Do not treat an old saved report as automatically current after an engine update. Compare recordings with the same camera, posture, mode and phase convention; a degree delta alone does not establish improvement. Inspect whether the knee marker follows the intended leg, especially where legs overlap. Neighbor and mirror/padding sensitivity remain material on this rider.

The documentation's 0–5° / 5–10° / >10° bands are **working MVP validation criteria**, not clinical validation. Applying them requires a real manual reference with the same points, side, exact frame and angle convention. Repeatability is supported on the tested machine/images; anatomical accuracy and recommendation appropriateness remain unresolved. The original user's unexpected low-saddle/closed-hip advice still occurs on a fresh analysis of their material.
