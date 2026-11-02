# Bike-fit engine diagnosis

Date: 2026-11-02 (Europe/Warsaw). This is a diagnostic report, not a repair.

Publication note: the GitHub change includes this report, reproduction scripts,
synthetic probe outputs and runtime versions. Private images, raw personal
landmarks, sessions and the REA capture bundle referenced below remain local and
are excluded from Git. See [README.md](README.md) for reproduction and evidence
availability. Recording probes accept a caller-supplied local path; the UI seed
helper copies small JPEGs to avoid the symlink-serving issue found during the run.

## Result and limits

The user's reported output **was reproduced on the supplied recording and exact selections**. It is not yet established which tool is anatomically correct. The most useful next investigation is a same-side, manually annotated comparison of the selected bottom frame and neighboring extension frames, followed by definition-matched comparison with MyVeloFit.

The current application faithfully applies its documented arithmetic and starter rules to its detected points. Several independent reliability defects were confirmed: low-confidence adjustment actions survive warnings, stored reports can be stale, cache identity omits image/model identity, and comparison treats invalid numeric sentinels as real measurements. These are not automatically the cause of this particular report. On this recording, high model visibility also coexists with a substantial neighboring-frame landmark discontinuity. Anatomical localization, phase selection, and differences in representative measurements remain the strongest case-specific leads.

No application logic, dependency declarations, lockfiles, or product documentation were changed. No fixes were applied. Diagnostic scripts/data are confined to this directory; the probes read the source video in place. No large source-video file is retained here: an additional local upload appeared during the investigation, and its byte-identical duplicate was verified by hash and replaced with a symlink to the unchanged Desktop original. Its extracted frames/report were preserved. No media was uploaded to an external service.

## Repository and execution identity

- Existing checkout: `/Users/bartoszwiacek/WebstormProjects/bike-fit`; origin `git@github.com:Bartosz-Wiacek/bike-fit.git`.
- Branch `main`; commit **`63393cb54712792b4e98bd1a3811a1c04e6f1a54`**. All application source line references below refer to this commit. No remote checkout or second repository was created. Remote HEAD was not fetched or claimed to match this local commit.
- Initial `git status --short` was empty. Final tracked-file diff remains empty; only diagnostic work is new.
- Read `AGENTS.md`, docs 04, 05, 06, 07, 09 and 10, and the REA skill plus runtime/recovery instructions. The skill's broader-investigation instructions were used to delegate independent backend and recording probes.
- Used existing `backend/.venv/bin/python` (**Python 3.14.2**, satisfying 3.11+), existing MediaPipe model, CPU delegate and IMAGE mode. Package versions are retained in `runtime-versions.json`.
- Frontend used pnpm 10.16.1 / Node 24.14.1. Missing installed packages were restored with `pnpm install --frozen-lockfile`; the lockfile and dependency declarations did not change. Offline installation initially lacked Next's tarball; normal frozen installation succeeded. No package versions were selected or upgraded.
- Local FastAPI and Next.js servers ran successfully. `diagnostic-server.py` imports the real application and services but redirects their storage/media roots to `runtime/`. Existing local sessions and cloud storage were not mutated. The new session was seeded with actual extracted frames and source metadata; **browser upload was not exercised**. This is not a claim of an uninterrupted upload-to-report browser capture.

Source video: `/Users/bartoszwiacek/Desktop/IMG_8666.mov`, 31,574,000 bytes, SHA-256 `78501a19ca28a4b9c996924210ecbd914111f276a3057fc939147f05f69d29df`. Model SHA-256: `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`.

## Exact user-case reproduction

User confirmed **triathlon/aero, balanced, bottom frame_012, top frame_002, stable frame_014**. Normal extraction produced 24 images from the 15.895-second, 954-frame recording (~60.019 fps). All JPEGs are upright **1080×1920**. OpenCV orientation metadata is 0 and autorientation is enabled.

Local diagnostic fit ID: `fit_ff29faaa44e1`. The real `AnalysisService` ran MediaPipe on those three selected JPEGs; the changed selection invalidated the prior pose cache. REA performed the dropdown selections, clicked analysis, waited for the report and opened the bottom overlay. All these action steps completed. The reproduced values exactly match the user's first screenshot:

| Measurement | Selected frame / timestamp | Reproduced value | Target / interpretation | Visibility-based confidence |
|---|---|---:|---|---|
| Knee at bottom | 012 / 7.614s | 123.7° | below 138–150° | high |
| Hip at top | 002 / 1.266s | 34.7° | below aero 45–65° | medium |
| Torso | 014 / 8.897s | 27.2° | informational, upright for aero | high |
| Shoulder | 014 / 8.897s | 92.4° | within 75–105° | high |
| Elbow | 014 / 8.897s | 117.6° | above 80–110° | high |

Summary: `needs_adjustment`. Actions: raise saddle 3–5 mm, review hip/cockpit position, and check reach/arm support. The user's fifth screenshot matches this recommendation set. Thus the mismatch with their expectation is reproducible on current source; stale output or missing dimensions is not needed to reproduce it.

Evidence: `runtime/data/reports/fit_ff29faaa44e1.json`, `runtime/data/pose_results/fit_ff29faaa44e1.json`, actual overlay JPEGs under `runtime/uploads/fit_ff29faaa44e1/overlays/`, `backend-runtime.log`, `user-video/metadata.json`, and REA E4 below.

## MyVeloFit comparison: observations versus inference

The five supplied screenshots are retained, unchanged, in `user-screenshots/`. The user identifies screenshots 1 and 5 as this app and 2–4 as MyVeloFit. The screenshots alone do not expose MyVeloFit's raw points, exact measured source frames, aggregation algorithm, model version or complete angle definitions.

| Field shown in MyVeloFit screenshot 2 | Value / displayed target | Comparison boundary |
|---|---|---|
| Knee Extension at bottom | 39° / 35–40° | Official convention is 180 minus the reported angle for our interior-angle notation: **141°**, target **140–145°**. This is inside our 138–150° target, so target choice alone cannot explain this saddle discrepancy. Our 123.7° corresponds to 56.3° in that notation, a remaining 17.3° measurement difference. |
| Hip Closed at top | 45° / 47–55° | It is already below its displayed target. Raw joint-center and phase definitions must be aligned before treating 45 versus 34.7 as a calibrated error. |
| Back Angle | 29° / 20–28° | Also flagged outside range there; not proof of an ideal fit. It is numerically close to our torso 27.2°, but exact marker definitions/aggregation are not established. |
| Shoulder Angle | 83° / 82–90° | Our 92.4° uses hip–shoulder–elbow. The screenshot does not establish a fully matched definition or same source frame. |
| Arm Angle | 102° / 80–110° | Our elbow is 117.6° on frame_014 and 105.1° on diagnostic frame_010. Snapshot/marker sensitivity needs checking before changing targets. |

MyVeloFit screenshot 4 labels saddle height and armpad reach in range, but also suggests changes to fore/aft and armpad height plus a crank-related note. These are observations of that report, **not recommendations adopted by this investigation**. Its report is not uniformly “all angles good.” Fore/aft, crank sizing and automatic phase detection must not be added to this MVP as a side effect of this diagnosis.

Official primary sources checked on 2026-11-02:

- [MyVeloFit knee-angle convention](https://www.myvelofit.com/fit-academy/common-causes-and-solutions-to-cycling-related-knee-pain/): explicitly instructs subtracting its reported knee angle from 180 to obtain the other convention. Only that definitional statement is used here, not its medical guidance.
- [MyVeloFit report explanation](https://www.myvelofit.com/fit-academy/myvelofit-s-bike-fit-report-explained/), Position Analysis: measurements represent recurring pedal positions across cycles; report images are representative rather than necessarily the actual measurement instant. Consequently computing an angle from a screenshot's representative skeleton would not validate the displayed table value.

## Finding ledger

### D01 — Correct aspect geometry in this recording; unsafe missing-dimensions fallback exists

- **Status:** confirmed.
- **Impact:** missing/partial dimensions silently switch normalized coordinates to an anisotropic metric and can reverse advice. However, this fresh user case has correct dimensions, so this is **not its demonstrated cause**.
- **Reproduction:** existing `test_report_pixel_scaling.py` produces 135.0° at 1920×1080 versus 150.6° without dimensions, changing below-range to above-range. On the user's actual points, a diagnostic counterfactual produces knee 101.79° without dimensions versus 123.66° with the correct portrait dimensions; the often-quoted 150.6° is not a universal fallback result.
- **Source:** `backend/app/services/report_service.py:533` (fallback/scaling), `backend/app/services/frame_service.py:138` (decode and actual `frame.shape` at 152), `backend/app/schemas/api.py:161` (frame schema permits optional dimensions).
- **Evidence:** passing scaling tests; `actual-dimension-counterfactual.json`; all 24 real frame records; `existing-data-aggregate.json` found 498 existing local frame records and none missing/zero dimensions. This aggregate is bounded to local storage, not R2 or historical deployments.
- **Reachability:** ordinary extraction assigns actual decoded width/height. Frontend omitting dimensions from its public frame DTO does not strip internal stored dimensions. Corrupt/legacy/internal records remain schema-valid and can reach the fallback; no public UI request directly supplies frame dimensions. No such record was found in the local inventory.
- **Smallest proposed repair:** derive/check dimensions from the actual JPEG when metadata is absent, or mark the affected measurement invalid; never silently assume a square normalized metric. No repair applied.
- **User-video occurrence:** correct-dimension path confirmed; fallback not observed.

### D02 — Portrait thumbnails hide anatomy although analysis and enlarged images preserve it

- **Status:** confirmed.
- **Impact:** both selection and report thumbnails force a 16:9 box with `object-cover`. The 1080×1920 recording is cropped, making pedal-phase/landmark inspection harder. Enlargement uses `object-contain`; the underlying image is not stretched and numerical geometry is unaffected by CSS.
- **Reproduction:** open this recording's frame-selection page, inspect a thumbnail and click to enlarge. Compare the full portrait JPEG to the central crop. At a 16:9 box with equal displayed width, only about 608/1920 vertical source pixels fit before cropping (~32%).
- **Source:** `frontend/app/fits/[fitId]/frames/frames-client.tsx:284` (thumbnail), `:357` (preview `object-contain`); `frontend/app/fits/[fitId]/report/report-frame-gallery.tsx:81` and `:133`.
- **Evidence:** actual JPEGs, source CSS, REA E3 candidate-preview action and E4 enlarged overlay; retained screenshots/DOM in REA bundle.
- **Smallest proposed repair:** preserve aspect/letterbox thumbnails and keep the existing enlarged manual-selection UI.
- **User-video occurrence:** confirmed portrait input and affected presentation; causal contribution to the user's earlier selection is a hypothesis.

### D03 — Uniform 24-frame sampling can alias cadence and offers no manual refinement

- **Status:** confirmed sampling property; specification limitation for phase coverage.
- **Impact:** regular temporal spacing does not guarantee diverse pedal phases or include true extension extrema. Preview Previous/Next steps only through existing candidates, not neighboring original video frames. Identical frame assignments across roles are also accepted; membership is validated, physiological phase is not.
- **Reproduction:** `_candidate_frame_indices(751,24)` returns 30,60,…,720. At 30 fps and exactly 60 rpm every selected sample has the same modeled crank phase. This is a deterministic synthetic cadence calculation, not a measured cadence claim about the user.
- **Source:** `backend/app/services/frame_service.py:209`; `frontend/app/fits/[fitId]/frames/frames-client.tsx:137`; membership-only checks `backend/app/api/fits.py:109` and `:305`.
- **Evidence:** `cache-comparison-probes.json` / `uniformSamplingAlias`; actual 24-frame contact sheet. User-video dense probe sampled 31 images around 2.699–3.699s: maximum left knee 136.096° at 3.165671s versus sparse candidate005 135.061°, only +1.035° and still below 138°. This does not establish a whole-video maximum or anatomically correct extrema.
- **Smallest proposed repair:** retain manual roles; first improve guidance and candidate presentation. If product scope is explicitly refined later, allow manual inspection of a short local neighborhood or choose a denser short segment. Do not add automatic crank detection.
- **User-video occurrence:** actual phase-dependent measurements confirmed; exact cadence aliasing not established and bounded dense sampling did not resolve the discrepancy.

### D04 — The user's bottom choice changes the knee result materially

- **Status:** confirmed output sensitivity; wrong anatomical phase remains a hypothesis.
- **Impact:** frame012 yields 123.7°, while another existing candidate005 yields 135.1° for the same model-selected side (+11.4°). Thus choosing a different candidate materially changes inferred saddle error. Even the latter remains below the current starter range and below MyVeloFit's converted 141°.
- **Reproduction:** same source and aero/balanced; analyze bottom012/top002/stable014, then compare to retained diagnostic bottom005/top002/stable010. Consult unrounded per-candidate points rather than comparing rounded report numbers only.
- **Source:** manual roles in `backend/app/services/analysis_service.py:45`; knee rule in `backend/app/services/report_service.py:117`; no pedal-phase validation in `backend/app/api/fits.py:305`.
- **Evidence:** exact user report and screenshots; `diagnostic-triplet/report.json`; `user-video/candidate-poses.json`; REA E2/E4.
- **Smallest proposed repair:** no automatic selection change justified. Inspect bottom012, candidate005 and dense0190 using the same manually identified near hip/knee/ankle, then improve guidance if the chosen phase is unsuitable.
- **User-video occurrence:** confirmed, including exact reported selection and values.

### D05 — High visibility does not certify accurate or consistently identified joint centers

- **Status:** confirmed output discontinuity; cross-leg/localization mechanism is a hypothesis.
- **Impact:** stable `selectedSide=left` can coexist with unstable point placement. Model visibility/presence are not independently measured angular accuracy.
- **Reproduction:** compare dense0194 at 3.232316s with dense0196 at 3.265639s. Selected-left knee changes from approximately (516,1150) to (461,1100), ~74 px; knee angle changes 126.811°→104.465° in 33.323 ms. Minimum hip/knee/ankle visibility rises 0.814→0.875, so both would be labeled high. The lower panel places the predicted left knee toward the overlapping-leg/top-tube region; manual anatomical ground truth is still required.
- **Source:** `backend/app/services/pose_service.py:122` (IMAGE inference), `backend/app/services/report_service.py:555` (minimum relevant visibility), `backend/app/services/side_selection.py:19`.
- **Evidence:** raw real-image inference in `user-video/dense/candidate-poses.json`, original neighboring JPEGs, and `user-video/dense/neighbor-joint-review.jpg`. This panel is a drawing of model predictions, not manual reference annotation or REA evidence.
- **Smallest proposed repair:** first create a small manually annotated real-cyclist regression case; expose/review uncertainty and selected markers before adjustment. No custom model, mode change, invented threshold, or automatic phase detector is justified by this probe.
- **User-video occurrence:** discontinuity confirmed; whether it causes the exact frame012 error and how many degrees are anatomically wrong remain unresolved.

### D06 — Session side is consistent, but the nearer side is not independently verified

- **Status:** confirmed behavior; specification limitation.
- **Impact:** selection averages six landmark visibility scores across all three selected images, chooses one side and uses it throughout. It cannot prove proximity, correct anatomical identity, or best leg localization on every individual frame. Ties choose left. An average can hide a weak measurement-specific point; the report later scores the relevant points separately.
- **Reproduction:** run `backend-probes.py` / `global_side`; one frame favors right, yet the session keeps left. On the real recording every ordinary candidate separately favors left (left average ~0.857–0.924 versus right ~0.514–0.594); the exact three-frame session also keeps left.
- **Source:** `backend/app/services/analysis_service.py:85`, `:177`; `backend/app/services/side_selection.py:19`–62.
- **Evidence:** nine existing side-selection tests, synthetic probe JSON and actual pose records.
- **Smallest proposed repair:** improve manual side/marker verification and preserve one side per session. No evidence supports replacing this with independent per-frame side switching.
- **User-video occurrence:** consistent left selection confirmed; actual anatomical identity/near-side accuracy unresolved.

### D07 — Presence is saved but eligibility/confidence uses visibility alone

- **Status:** confirmed behavior; specification limitation.
- **Impact:** low presence alone does not lower confidence or suppress an adjustment. Even high presence would not establish localization accuracy.
- **Reproduction:** synthetic `high_visibility_low_presence` keeps visibility0.95 and sets presence0.01; report retains high confidence and good145° knee. This extreme combination was not observed on the user recording (minimum selected-left presence across normal candidates was ~0.989).
- **Source:** `backend/app/services/pose_service.py:181`, `:196`, `:230`; `backend/app/services/report_service.py:555`.
- **Evidence:** `backend-probes.json`; actual full landmark records.
- **Smallest proposed repair:** label model-score meaning honestly and validate accuracy against manually marked images; define an evidence-backed presence eligibility policy before adding numeric rules.
- **User-video occurrence:** low-presence mechanism not observed.

### D08 — Low-confidence warnings retain specific bicycle corrections

- **Status:** confirmed.
- **Impact:** severity/prose are softened, but the concrete adjustment remains. Recording-quality advice is added alongside it. An invalid report can also retain advice from its other valid measurements; report-level failure is not a universal adjustment gate.
- **Reproduction:** `low_visibility_134_knee`: ankle visibility0.1, knee134°, summary low_confidence, yet `nextAction` still asks to raise the saddle3–5mm. Existing confidence test checks downgraded severity/message but not removal of nextAction.
- **Source:** `backend/app/services/report_service.py:283`, `:349`, `:376`–392; frontend renders nextAction unchanged at `frontend/app/fits/[fitId]/report/page.tsx:107`.
- **Evidence:** `backend-probes.json`; passing `test_measurement_confidence.py:72`; direct source path to rendered action.
- **Smallest proposed repair:** replace low-confidence-related corrections with reselect/re-record/inspect actions; keep numerical uncertainty visible. Decide explicitly how report failure gates remaining adjustments.
- **User-video occurrence:** exact report's low-visibility case was not observed (knee high, hip medium); this defect is not needed to reproduce its advice.

### D09 — Angle arithmetic matches the specification; comparisons must match conventions

- **Status:** confirmed.
- **Impact:** raw numeric comparison across apps can be misleading. MyVeloFit39° knee converts to141° under its documented convention; our123.7° remains a materially different measurement after conversion.
- **Reproduction:** run angle and scaling tests; use retained real points and the same vertices below. Do not subtract180 for every joint just because knee requires a conversion.
- **Source:** `backend/app/services/angle_service.py:13`–54; documented definitions in `docs/07-pose-analysis-spec.md`; external convention sources linked above.
- **Evidence:** passing deterministic tests and real report. Angles use 2D x/y only; z/world landmarks are not used. No camera calibration or perspective correction is established.
- **Smallest proposed repair:** no point-order/complement rewrite. Clarify conventions in presentation and validate marker placement on matching images.
- **User-video occurrence:** exact numeric outputs and convention mismatch confirmed; MyVeloFit's exact raw-point definitions for the other fields remain unresolved.

| Measurement | Frame | Points / vertex | Convention and unit |
|---|---|---|---|
| kneeAngleBottom | bottom | hip–**knee**–ankle | interior0–180°, degrees |
| hipAngleTop | top | shoulder–**hip**–knee | interior0–180°, degrees |
| torsoAngle | stable | hip→shoulder versus image horizontal | acute0–90°, degrees, mirrored for riding direction |
| shoulderAngle | stable | hip–**shoulder**–elbow | interior0–180°, degrees |
| elbowAngle | stable | shoulder–**elbow**–wrist | interior0–180°, degrees |

### D10 — Targets match the docs; goal is inert and several ranges are shared across postures

- **Status:** specification limitation, confirmed implementation.
- **Impact:** comfort/balanced/performance change stored/report metadata but not measurements, targets or advice. Knee138–150, shoulder75–105 and elbow80–110 are shared by road/aero. Hip differs (road50–70, aero45–65); torso interpretation buckets differ. These are documented starter assumptions, not validated individualized thresholds.
- **Reproduction:** `backend-probes.py` goal variants are identical; hip47 is below road range but inside aero range. Compare exact user's report to docs07. MyVeloFit's screenshot-specific targets differ and its representative multi-cycle measurements are a different design.
- **Source:** `backend/app/services/report_service.py:58`, `:117`–164; docs07 measurements/recommendations; no documented goal-to-range mapping exists.
- **Evidence:** passing report tests and probe JSON. For the knee, MyVeloFit's converted141° would pass our target as well; this case cannot be fixed merely by copying its target interval. For hip, both supplied reports classify their own closed-hip values below their respective intervals.
- **Smallest proposed repair:** clarify goal's current effect and validate range assumptions/definitions before any product-document change. Do not invent offsets or thresholds or copy another app's numbers without matching its measurement protocol.
- **User-video occurrence:** actual target application confirmed; appropriateness of targets for this rider is unresolved.

### D11 — Reports remain readable after selection/input/engine changes

- **Status:** confirmed.
- **Impact:** saving new selections changes session state but does not invalidate the old report. GET report and compare do not require current session status, selected-frame match or engine/rule version. A caller can see an old report until analysis is explicitly rerun. New UI analysis does save+analyze before navigation, which mitigates its normal button path.
- **Reproduction:** isolated live HTTP probe saves a new bottom frame (200), then GET report (200): session bottom002, report bottom001. `cache-comparison-probes.json` preserves the result.
- **Source:** `backend/app/services/storage_service.py:108` (attach selected frames), `backend/app/api/fits.py:170`, `:231`; frontend safe save+analyze sequence at `frontend/app/fits/[fitId]/frames/frames-client.tsx:197`.
- **Evidence:** actual local HTTP calls, runtime log, source. FitReport has no engine/rule provenance validation on read. Local aggregate found23 existing reports and63 pose records lacking analysisVersion, but those are not attributed to this movie or to a specific earlier engine.
- **Smallest proposed repair:** invalidate/mark reports stale when inputs change; internally record and validate input/analysis/rule fingerprints before serving/comparing, preserving the public API contract.
- **User-video occurrence:** not necessary for this mismatch: fresh exact-selection analysis reproduces the supplied screenshots. Historical report provenance was not established.

### D12 — Pose cache matches version and frame IDs, not content identity

- **Status:** confirmed.
- **Impact:** changed selection IDs or a different ANALYSIS_VERSION trigger inference, correctly. But replacing a video/re-extracting content under the same frame IDs, or changing a model without bumping the string, can reuse old landmarks. Extracted filenames restart at frame001. Re-upload retains selectedFrames; no video/frame digest participates in the cache key.
- **Reproduction:** isolated service probe attaches a replacement VideoAsset and same-ID frame list; `_pose_results_match_selection` still returns true. This validates the cache-key defect, not a claim that a particular historical video was replaced through the browser.
- **Source:** `backend/app/api/fits.py:334`–357; `backend/app/services/analysis_service.py:14` (`0.2.0`); `backend/app/services/storage_service.py:73`, `:84`; frame naming `backend/app/services/frame_service.py:147`.
- **Evidence:** `cache-comparison-probes.json`; passing existing API-helper tests cover version mismatch and different IDs, not content replacement. Gallery Date.now cache busting and API `cache:no-store` do not invalidate stored pose/report JSON.
- **Smallest proposed repair:** invalidate downstream state on upload/extraction and include source/frame/model identity in internal cache provenance.
- **User-video occurrence:** not observed in the fresh exact replay.

### D13 — Invalid numeric sentinels enter before/after differences as real degrees

- **Status:** confirmed.
- **Impact:** missing ankle creates knee value0/statusinvalid, yet comparison can report0→145 as +145° even when the before report failed. Confidence, validity, bike type, goal, side, phase/input provenance and engine compatibility are not checked. The UI displays plain values/deltas without uncertainty or target-distance evaluation.
- **Reproduction:** create a synthetic failed before report with missing ankle and a valid145° after report; live GET `/fits/compare` returns200 and knee before0, after145, change145. Ordinary invalid knee recommendations are correctly suppressed; this failure is downstream.
- **Source:** invalid sentinel `backend/app/services/report_service.py:252`; `backend/app/api/fits.py:231`–292; `frontend/app/compare/page.tsx:130` vicinity.
- **Evidence:** `cache-comparison-probes.json` / failedReportComparison and backend runtime HTTP log; missing/sanity tests pass but do not cover this combination.
- **Smallest proposed repair:** omit/reject invalid or incompatible measurements and refuse comparison of failed/stale reports; preserve existing response fields. Expose uncertainty only through a separately reviewed compatible design. Do not claim improvement from a raw degree change.
- **User-video occurrence:** not tested with a real second recording; reproduced on synthetic own sessions only. Generic changed-count summary matches the implementation note in docs05, while docs04's target-progress aspiration remains unimplemented.

### D14 — Missing/implausible points are generally invalidated, but invalid numbers and drawing boundaries need care

- **Status:** confirmed synthetic behavior; real-image boundary impact unresolved.
- **Impact:** absent ankle invalidates knee and suppresses its saddle recommendation. An implausible45° knee is also invalidated. Report/UI still carry numeric values (0 sentinel or the implausible value). Points outside normalized bounds can yield a plausible high-confidence angle while drawing clamps them to edges, so drawn and computed geometry can diverge on malformed/out-of-frame input.
- **Reproduction:** `backend-probes.py` missing_ankle, high_visibility_45_knee and out_of_image_but_sane_angle. Translation outside frame preserves computed145°, whereas drawn points clamp to the same corner.
- **Source:** `backend/app/services/report_service.py:187`, `:252`, `:447`, `:533`, `:569`, `:813`; `backend/app/services/pose_service.py:308`; unrestricted floats in `backend/app/schemas/api.py:206`; numeric frontend rendering `frontend/app/fits/[fitId]/report/page.tsx:204`.
- **Evidence:** backend-probes JSON and missing/sanity tests. Exact user's required selected points were within the image; no coordinate-bound failure was observed there.
- **Smallest proposed repair:** validate required points against image bounds, keep invalid values visually distinct from measurements, and ensure all consumers respect status. Do not clamp coordinates before calculation to manufacture valid anatomy.
- **User-video occurrence:** not observed for these three selected frames.

### D15 — Existing tests establish deterministic plumbing, not real-cyclist accuracy

- **Status:** confirmed coverage limitation.
- **Impact:** green tests do not validate MediaPipe joint-center error, camera projection, correct manual phase, or recommendations against trusted fitting data.
- **Reproduction:** inspect the listed tests and fixtures. `test_fits_api.py` calls private helpers, not full HTTP routes. Existing frame tests mock VideoCapture. R2 tests use fake storage, zero-valued generated images and FakePoseService; real JPEG/overlay encoding there tests file plumbing, not cyclist detection. No checked-in cyclist-image ground truth or annotated video accuracy assertion was found in this bounded repository inspection.
- **Source:** `backend/tests/test_fits_api.py:1`, `backend/tests/factories.py:21`, `backend/tests/test_frame_service.py:10`, `backend/tests/test_r2_media_services.py:98`, `:159`, `:254`; requirements in docs10.
- **Evidence:** entire existing suite: **102 passed in21.72s**, `existing-tests.log`. Relevant files include test_angle_service, test_report_pixel_scaling, test_report_service, test_measurement_confidence, test_side_selection, test_fits_api, test_frame_service, test_video_service and test_r2_media_services. Independent delegated focused subset (61 tests) also passed before coordination eliminated further duplicate runs.
- **Smallest proposed repair:** add a small, consented real-image fixture with manually annotated same-side points and explicit angle convention, plus targeted stale-cache/invalid-comparison/low-confidence-action regressions after fixes are approved. No tests were added to the app in this diagnostic stage.
- **User-video occurrence:** real inference and runtime replay were performed in this investigation (24 normal +31 dense diagnostic inferences, plus actual three-image API analyses); anatomical accuracy remains unvalidated.

### D16 — Measurement-card diagrams are fixed illustrations, not measured geometry

- **Status:** confirmed.
- **Impact:** the diagram next to a number can look inconsistent with that number. Its line/vertex coordinates are fixed by measurement name; only the numeric label changes. These illustrations are separate from the real, pixel-based overlays on selected JPEGs.
- **Reproduction:** inspect the user's first screenshot (for example the torso illustration labeled27.2°) and `AngleDiagram`: `value` is used as text while `angleDiagrams[measurementName]` supplies constant points. Different reports retain the same diagram shape.
- **Source:** `frontend/app/fits/[fitId]/report/page.tsx:222` (`AngleDiagram`) and its fixed `angleDiagrams` configuration.
- **Evidence:** supplied screenshot01, source and E4 report DOM. Real overlay JPEGs were separately inspected and use the actual selected point positions.
- **Smallest proposed repair:** explicitly label these as schematic illustrations or draw a convention-matched schematic from the supplied value; preserve the real-image overlay for anatomical verification.
- **User-video occurrence:** confirmed presentation; it does not explain the calculated numeric values.

## REA evidence and runtime boundaries

Retained canonical bundle: `rea-evidence.json`. IDs:

| Alias | Evidence ID | Scope |
|---|---|---|
| E0 | `ev_8229d1382cb5a4597d5be74b16d954fc1322acddd6e88103bbeae279b83ff766` | list_browser_targets on dedicated profile |
| E1 | `ev_3fa5b741d4715da9d52293c6c1e2a7b0cd8717d473ee32a25bc5dfb9caf8251e` | local home scenario after recovery |
| E2 | `ev_01355c0728659bfcc146903aff0c775b0c4d9505ef61e6fa30eda064531f9787` | diagnostic005/002/010 selection, real analysis, report |
| E3 | `ev_e52654b02c1387ce7b0d3d35a133c605138539362541b3da11764073da9e72ce` | candidate thumbnail/portrait preview after harness correction |
| E4 | `ev_b9363f3050270825a4a914ab19f5278135aed02d8ffe575f0f1a7b797e370ee8` | exact user's012/002/014 selections, real analysis, report and bottom-overlay preview |

No suitable existing application/CDP listener was established from local listener inventory. An owned, separate Chrome profile was started, with port0; endpoint64697 was read from that profile's DevToolsActivePort file. `list_browser_targets` established the target ID; no private/random tab or guessed CDP endpoint was used. Observers started before the declared actions. This was active scenario execution, not passive observation presented as clicking.

The first scenario encountered a local frontend connection refusal after the sandbox blocked binding port3000. REA reported `cleanup_incomplete` without an Evidence ID. Recovery instructions were read; provider source showed retained cleanup leases are retried before a subsequent scenario. After starting the local server with authorized host permissions, the provider recovered and successful scenarios reported `disconnected-external`. No setup/doctor/configuration rewrite was run.

An early diagnostic static-media mount rejected symlinks, so E2 candidate thumbnails returned404/ORB even though its analysis and final report overlays succeeded from actual source JPEG paths. This was a harness issue, not diagnosed as a production application defect. The diagnostic symlinks were replaced with small JPEG copies; E3 preview then had zero failed requests. E4 had one initial overlay request aborted during cache-busting/rerender; later overlay fetch/preview succeeded.

All declared E4 actions completed; captures nevertheless report **incomplete / missing events** because some selected network content was unavailable. Preserve that limitation: no claim of exhaustive network history, packet bytes, initiator stacks, prior activity or perfect event coverage is made. REA cannot see Python internals. Python claims are supported separately by retained service inputs/results, local API responses/logs and tests. Server-rendered Next report fetching can occur outside the page's visible fetch history. E4 DOM/screenshot and backend HTTP200 logs corroborate the displayed exact report.

Initial MediaPipe invocation inside the tool sandbox native-aborted with NSGL/DrishtiMetalHelper unavailable despite requesting CPU. The same existing environment/model outside the sandbox succeeded on all probes. This is recorded as host-access behavior, not blamed on the product. The log's MediaPipe `NORM_RECT without IMAGE_DIMENSIONS` warning is an internal graph warning and is **not evidence** that our stored JPEG width/height was missing.

## Checks and residual questions

- Existing backend suite:102 passed. Focused delegated subset:61 passed. Frontend `pnpm exec tsc --noEmit --incremental false`: passed (empty error log); dev server and real pages ran. No separate production build or real R2 replay was performed.
- Browser upload was not replayed. Real metadata decoding/extraction were exercised directly with the actual services; selection, analysis and report were exercised through the actual local UI/API. Synthetic local HTTP probes covered stale report read and invalid before/after. No actual second post-adjustment recording was supplied.
- The dedicated Chrome process/profile was stopped/removed after capture; the local frontend/backend were left running for report review. `cleanup.json` records the cleanup and retained original-video reference. Additional local upload requests visible in backend logs were not attributed to the declared REA scenarios, and are not claimed as an agent-observed browser upload flow.
- Three independent IMAGE detections are intentional MVP design, not an automatically diagnosed bug. Diagnostic dense inference did not change the application or add phase detection.
- Camera yaw/roll, exact anatomical joint centers, long-term repeatability and actual ideal bike setup are unresolved. No recommendation to change this rider's saddle/cockpit follows from this investigation alone.

| Requested question | Coverage |
|---|---|
| Dimensions, orientation, thumbnails, overlay, missing dims | answered for current file; malformed/other-codec behavior only partially covered |
| 24 samples and phase coverage | deterministic alias confirmed; real bounded dense check; whole-video anatomical extrema unresolved |
| MediaPipe quality, side, visibility/presence | actual model points/scores and discontinuity observed; ground truth unresolved |
| Every angle convention | local definitions verified; MyVeloFit knee conversion verified; other raw definitions/aggregation not fully matched |
| Missing/low-confidence/inconsistent propagation | deterministic/API defects reproduced; no real low-visibility recording supplied |
| Road/aero/goal rules | implementation/spec agreement checked; biomechanical validity unresolved |
| Cache/versioning | local reproducible defects; exact current mismatch also reproduced fresh |
| Test realism | suite run/coverage inspected; no existing real-cyclist accuracy regression found |

## First case to reproduce next

Keep the existing three-image MVP and the same recording. Manually identify the **same near-side hip/knee/ankle** on user bottom012 (7.614s), candidate005 (3.182s) and dense0190 (3.165671s), and on the suspicious dense0194/0196 pair. Recompute the documented interior angle using pixel coordinates. Compare that reference to saved MediaPipe points, then align MyVeloFit's converted141° with its representative phase protocol rather than a screenshot thumbnail. For upper body, compare stable014 elbow117.6° against stable010105.1° using manual shoulder/elbow/wrist centers. This separates phase-choice error, anatomical localization error and differing aggregation/target assumptions before any repair or threshold change.

The diagnostic stage has reproduced the user's reported symptom and found independent defects. It is **not a complete validation of fitting accuracy or a proven single root cause**.
