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
