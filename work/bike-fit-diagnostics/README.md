# Diagnostic artifacts

Stage 02 is recorded in [02-reproduction.md](02-reproduction.md): independent
geometry/rule regressions, strict expected failures, own-API reproductions, and a
private real-MediaPipe baseline separating identical-frame repeats from adjacent
source-frame selections. Production code and existing tests remain unchanged.

From the repository root:

```sh
PYTHONPATH=backend backend/.venv/bin/python -m pytest -q -rx backend/tests work/bike-fit-diagnostics/test_reproduction.py
backend/.venv/bin/python -m pytest -q --runxfail work/bike-fit-diagnostics/test_reproduction.py
backend/.venv/bin/python work/bike-fit-diagnostics/reproduction_cases.py --http
backend/.venv/bin/python work/bike-fit-diagnostics/recording_baseline.py /absolute/path/to/recording.mov
```

`--runxfail` is expected to exit 1 before repairs. `--http` needs permission to
bind an ephemeral loopback port. Recording defaults are the documented manual
012/002/014 selection for the diagnosed video; override `--bottom`, `--top`, and
`--stable` for another manual triplet. It decodes only the selected candidates
and immediate source-frame neighbors, and saves each run under ignored
`baseline-private/`. No ground-truth annotations are supplied.

Read [01-diagnosis.md](01-diagnosis.md) for findings, source identity, reproduction
steps, test results, REA Evidence IDs and unresolved accuracy questions. This PR
contains diagnosis only; it does not repair application behavior.

The committed JSON outputs contain synthetic probe results and package versions.
The recording, extracted photos, screenshots, raw personal landmarks, local
sessions, browser captures and logs stay local and are excluded by this folder's
allowlist. References to those artifacts in the report describe locally retained
evidence; the private files are intentionally absent from GitHub. No secrets or
source video are required to review the source-backed findings.

## Reproduce synthetic probes

From the repository's `backend` directory, using its existing environment:

```sh
PYTHONPATH=. .venv/bin/python ../work/bike-fit-diagnostics/backend-probes.py
```

For the HTTP/cache probes, start the isolated diagnostic server from the repository
root, then run the probe in another terminal:

```sh
backend/.venv/bin/python work/bike-fit-diagnostics/diagnostic-server.py
backend/.venv/bin/python work/bike-fit-diagnostics/cache-comparison-probes.py
```

Port 8000 must be available. The harness imports the existing FastAPI app and
redirects storage/media services to this folder's ignored `runtime/` directory;
the HTTP probe creates synthetic sessions there. It is a local diagnostic harness,
not a deployment entry point. Do not run retention cleanup against diagnostic
source-video references.

## Reproduce private recording probes

The user must supply the recording locally. From `backend`:

```sh
PYTHONPATH=. .venv/bin/python ../work/bike-fit-diagnostics/user-video-probe.py /absolute/path/to/recording.mov
PYTHONPATH=. .venv/bin/python ../work/bike-fit-diagnostics/user-video-dense-probe.py /absolute/path/to/recording.mov
PYTHONPATH=. .venv/bin/python ../work/bike-fit-diagnostics/render-dense-review.py
```

These probes generate ignored local images/landmarks, without copying the source
video. The dense probe intentionally covers the diagnosed recording's 2.7–3.7s
window; the review panel uses its specific frame indices and crop. It is not a
general-purpose phase detector. MediaPipe needs the existing model and host
runtime access described in the report.

After ordinary extraction, `seed-runtime.py` creates an isolated aero/balanced
session with small JPEG copies for UI review. Start `diagnostic-server.py` and the
existing frontend with pnpm; open the printed fit ID's frame-selection page and
manually choose the documented roles. Seeding does not select phases or run
analysis. The source recording path stays in ignored local metadata.

Existing validation from the diagnostic run: 102 backend tests passed and
frontend TypeScript checking passed. Synthetic tests and real model scores do
not establish anatomical ground truth.
