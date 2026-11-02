"""Synthetic diagnostics only: no MediaPipe inference or anatomical ground truth.

Run from the repository root with backend/.venv/bin/python <this file>.
All generated reports use small in-bounds points and explicit image dimensions.
"""
import json
import os
import sys
import tempfile
import socket
import threading
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))
os.environ["STORAGE_PROVIDER"] = "local"

from app.api import fits
from app.schemas import CreateFitSessionRequest, SaveSelectedFramesRequest, VideoAsset
from app.services.analysis_service import ANALYSIS_VERSION
from app.services.report_service import ReportService
from app.services.storage_service import StorageService
from tests.factories import (
    bottom_landmarks, make_fit_session, make_frames, make_pose_results,
    stable_landmarks, top_landmarks,
)


def bounded(points):
    # Uniform translation and scaling preserve all angles. Unlike the old
    # factories, these synthetic normalized points lie inside the image.
    return {name: (0.2 + x * 0.25, 0.25 + y * 0.25) for name, (x, y) in points.items()}


def poses(knee=145, hip=60, ankle_visibility=0.95):
    return make_pose_results(
        bottom=bounded(bottom_landmarks(knee)), top=bounded(top_landmarks(hip)),
        stable=bounded(stable_landmarks()), bottom_visibility={"ankle": ankle_visibility},
    )


def frames():
    return make_frames(dims={f"frame_{i:03d}": (1000, 1000) for i in range(1, 4)})


def report(points=None, images=None, bike="road", goal="balanced"):
    return ReportService().build_report(
        make_fit_session(bike).model_copy(update={"goal": goal}),
        frames() if images is None else images, poses() if points is None else points,
    )


PIXEL_KNEE = {"hip": (960, 0), "knee": (960, 540), "ankle": (1500, 1080)}


def geometry_report(width=1920, height=1080, mirror=False, rotate=False):
    points = poses()
    coords = PIXEL_KNEE
    if mirror:
        coords = {name: (1920 - x, y) for name, (x, y) in coords.items()}
    if rotate:
        coords = {name: (1080 - y, x) for name, (x, y) in coords.items()}
    image_width, image_height = (1080, 1920) if rotate else (1920, 1080)
    for p in points[0].landmarks:
        if p.name in coords:
            p.x, p.y = coords[p.name][0] / image_width, coords[p.name][1] / image_height
    images = frames()
    images[0] = images[0].model_copy(update={"width": width, "height": height})
    return report(points, images)


def seed(storage, missing=False):
    fit = storage.create_fit_session(CreateFitSessionRequest(bikeType="road", goal="balanced"))
    fit = storage.attach_video(fit, VideoAsset(id="original", storagePath="synthetic-unused"))
    images = frames()
    fit = storage.attach_extracted_frames(fit, images)
    fit = storage.attach_selected_frames(fit, SaveSelectedFramesRequest(
        bottomFrameId="frame_001", topFrameId="frame_002", stableFrameId="frame_003"))
    points = poses()
    for p in points:
        p.fitSessionId = fit.id
        p.analysisVersion = ANALYSIS_VERSION
    if missing:
        points[0].landmarks = [p for p in points[0].landmarks if p.name != "ankle"]
    storage.attach_pose_results(fit, points)
    result = ReportService().build_report(fit, images, points)
    fit = storage.attach_report(fit, result)
    return fit, images, points, result


def synthetic_baseline():
    def knee(result):
        return result.measurements.kneeAngleBottom.model_dump(exclude_none=True)
    low = report(poses(knee=134, ankle_visibility=0.1))
    output = {
        "evidenceType": "synthetic; no detector executed",
        "D01": {"pixelPoints": PIXEL_KNEE, "withDimensions": knee(geometry_report()),
                "withoutDimensions": knee(geometry_report(None, None)),
                "partialDimensions": knee(geometry_report(1920, None))},
        "D08": {"knee": knee(low), "summary": low.summary.model_dump(),
                "recommendations": [r.model_dump(exclude={"id", "createdAt", "fitSessionId"})
                                    for r in low.recommendations]},
    }
    from app.services import angle_service
    out_of_bounds = poses()
    for point in out_of_bounds[0].landmarks:
        point.x += 2
        point.y += 2
    output["D14-B"] = {"knee": knee(report(out_of_bounds)),
                        "note": "Uniform translation by (2,2) is outside the normalized image; angle unchanged"}
    output["D14-N"] = {"nonfiniteInput": "A=(NaN,0), B=(0,0), C=(1,1)",
                        "calculatedAngle": angle_service.calculate_angle((float("nan"), 0), (0, 0), (1, 1))}
    # Route handlers are real, but this part is an in-process service/route
    # probe, not an HTTP transport test. A temporary store isolates all writes.
    previous = fits.storage_service
    try:
        with tempfile.TemporaryDirectory() as temporary:
            store = StorageService(data_dir=Path(temporary))
            fits.storage_service = store
            fit, images, points, _ = seed(store)
            fits.save_selected_frames(fit.id, SaveSelectedFramesRequest(
                bottomFrameId="frame_002", topFrameId="frame_001", stableFrameId="frame_003"))
            output["D11"] = {"sessionBottom": store.get_fit_session(fit.id).selectedFrames.bottom,
                              "reportBottom": fits.get_fit_report(fit.id).frames.bottom.frameId}
            replacement, images, points, _ = seed(store)
            replacement = store.attach_video(replacement, VideoAsset(id="replacement", storagePath="different"))
            replacement = store.attach_extracted_frames(replacement, images)
            output["D12"] = {"cacheMatchesAfterReplacement": fits._pose_results_match_selection(replacement, points)}
            invalid, _, _, _ = seed(store, missing=True)
            valid_after, _, _, _ = seed(store)
            comparison = fits.compare_fit_sessions(invalid.id, valid_after.id)
            knee_difference = comparison.differences.get("kneeAngleBottom")
            output["D13"] = knee_difference.model_dump() if knee_difference is not None else None
    finally:
        fits.storage_service = previous
    return output


def http_json(url, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.status, json.load(response)


@contextmanager
def local_api(storage, analysis=None, reports=None):
    """Own loopback HTTP server, temporary storage, no external service calls.

    Use sequentially in a standalone diagnostic process; route globals are
    restored afterwards. No TestClient/httpx dependency is needed.
    """
    import uvicorn
    from app.main import app

    old = (fits.storage_service, fits.analysis_service, fits.report_service)
    fits.storage_service = storage
    if analysis is not None:
        fits.analysis_service = analysis
    if reports is not None:
        fits.report_service = reports
    server = None
    worker = None
    try:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(128)
            url = f"http://127.0.0.1:{listener.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
            worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            worker.start()
            deadline = time.monotonic() + 10
            while not server.started:
                if not worker.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Diagnostic HTTP server did not start")
                time.sleep(0.02)
            yield url
    finally:
        if server is not None:
            server.should_exit = True
        if worker is not None:
            worker.join(timeout=10)
            if worker.is_alive():
                raise RuntimeError("Diagnostic server cleanup did not finish")
        fits.storage_service, fits.analysis_service, fits.report_service = old


def http_baseline():
    with tempfile.TemporaryDirectory() as temporary:
        storage = StorageService(data_dir=Path(temporary))
        valid, _, _, _ = seed(storage)
        invalid, _, _, _ = seed(storage, missing=True)
        valid_after, _, _, _ = seed(storage)
        with local_api(storage) as url:
            save_status, _ = http_json(url + f"/fits/{valid.id}/selected-frames", {
                "bottomFrameId": "frame_002", "topFrameId": "frame_001", "stableFrameId": "frame_003"})
            report_status, current = http_json(url + f"/fits/{valid.id}/report")
            compare_status, comparison = http_json(
                url + f"/fits/compare?beforeFitId={invalid.id}&afterFitId={valid_after.id}")
        return {
            "D11": {"saveHTTP": save_status, "reportHTTP": report_status,
                    "sessionBottom": storage.get_fit_session(valid.id).selectedFrames.bottom,
                    "reportBottom": current["frames"]["bottom"]["frameId"]},
            "D13": {"compareHTTP": compare_status,
                    "knee": comparison["differences"].get("kneeAngleBottom")},
        }


if __name__ == "__main__":
    output = synthetic_baseline()
    if "--http" in sys.argv:
        output["http"] = http_baseline()
    print(json.dumps(output, indent=2, allow_nan=False))
