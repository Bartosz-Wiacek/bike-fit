"""Local private baseline: actual JPEG -> actual MediaPipe -> HTTP report.

No mock detector, no full-video inference, no automatic phase selection.
The defaults reproduce the manually selected roles documented in 01-diagnosis.
Run from the repo root; all photos, raw landmarks and reports stay ignored.
"""
import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from reproduction_cases import HERE, StorageService, http_json, local_api
import cv2
from app.schemas import CreateFitSessionRequest, ExtractedFrame, VideoAsset
from app.services.analysis_service import ANALYSIS_VERSION, AnalysisService
from app.services.frame_service import FrameService
from app.services.pose_service import PoseService
from app.services.report_service import ReportService

NAMES = ("kneeAngleBottom", "hipAngleTop", "torsoAngle", "shoulderAngle", "elbowAngle")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


class ObservedPoseService(PoseService):
    """Records actual model outputs; does not replace or alter inference."""
    def __init__(self):
        super().__init__()
        self.observations = []

    def detect_landmarks(self, image_path):
        result = super().detect_landmarks(image_path)
        self.observations.append({"imageSha256": digest(image_path),
                                  "landmarks": {name: asdict(p) for name, p in result.items()}})
        return result


def summary(result):
    return {"selectedSide": result["selectedSide"], "summary": result["summary"],
            "measurements": {name: result["measurements"][name] for name in NAMES},
            "recommendations": result["recommendations"], "warnings": result["warnings"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--bottom", default="frame_012")
    parser.add_argument("--top", default="frame_002")
    parser.add_argument("--stable", default="frame_014")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("At least two exact-frame repetitions are required")
    source = args.video.resolve(strict=True)
    run = HERE / "baseline-private" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    run.mkdir(parents=True)
    storage = StorageService(data_dir=run / "data")
    detector = ObservedPoseService()
    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise RuntimeError("Source video cannot be opened")
    try:
        properties = {name: capture.get(prop) for name, prop in (
            ("fps", cv2.CAP_PROP_FPS), ("frameCount", cv2.CAP_PROP_FRAME_COUNT),
            ("width", cv2.CAP_PROP_FRAME_WIDTH), ("height", cv2.CAP_PROP_FRAME_HEIGHT),
            ("orientationMeta", cv2.CAP_PROP_ORIENTATION_META),
            ("orientationAuto", cv2.CAP_PROP_ORIENTATION_AUTO))}
        indices = FrameService()._candidate_frame_indices(int(properties["frameCount"]), 24)
        identity = {
            "capturedAtUTC": datetime.now(UTC).isoformat(),
            "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip(),
            "video": {"path": str(source), "sha256": digest(source), "bytes": source.stat().st_size,
                      "opencv": properties},
            "model": {"name": f"MediaPipe Pose Landmarker ({detector.model_path.stem})", "path": str(detector.model_path),
                      "sha256": digest(detector.model_path), "mode": "IMAGE", "delegate": "CPU",
                      "minDetectionConfidence": detector.min_detection_confidence,
                      "otherOptions": "PoseLandmarkerOptions defaults for the recorded mediapipe version"},
            "engineVersion": ANALYSIS_VERSION, "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {name: importlib.metadata.version(name) for name in (
                "mediapipe", "opencv-python-headless", "numpy", "fastapi", "pydantic", "uvicorn")},
            "selection": {"bottom": args.bottom, "top": args.top, "stable": args.stable},
            "bikeType": "triathlon_aero", "goal": "balanced",
            "convention": "2D pixel-space interior angles at knee/hip/shoulder/elbow; acute torso to image horizontal",
            "manualAnnotations": "not supplied; detector outputs are not ground truth",
            "timestampConvention": "decoded source index / nominal OpenCV fps; not container presentation timestamps",
        }
        write(run / "identity.json", identity)
        fit = storage.create_fit_session(CreateFitSessionRequest(bikeType="triathlon_aero", goal="balanced"))
        fit = storage.attach_video(fit, VideoAsset(id="local_baseline", storagePath=str(source)))
        image_dir = run / "uploads" / fit.id / "frames"
        image_dir.mkdir(parents=True)
        # Decode only selected candidates and +/- one source-frame neighbors.
        selected = {role: indices[int(frame_id.split("_")[1]) - 1]
                    for role, frame_id in identity["selection"].items()}
        images = []
        for index in sorted({i + delta for i in selected.values() for delta in (-1, 0, 1)}):
            if not 0 <= index < properties["frameCount"]:
                raise ValueError("A selected neighborhood lies outside the video")
            capture.set(cv2.CAP_PROP_POS_FRAMES, index)
            ok, image = capture.read()
            if not ok:
                raise RuntimeError(f"Cannot decode source frame {index}")
            frame_id = f"source_{index:04d}"
            path = image_dir / f"{frame_id}.jpg"
            if not cv2.imwrite(str(path), image):
                raise RuntimeError("Cannot save diagnostic JPEG")
            images.append(ExtractedFrame(id=frame_id, timestampSeconds=index / properties["fps"],
                imagePath=str(path.relative_to(run)), imageUrl=f"/static/fits/{fit.id}/frames/{frame_id}.jpg",
                width=image.shape[1], height=image.shape[0], createdAt=datetime.now(UTC)))
        fit = storage.attach_extracted_frames(fit, images)
        write(run / "frames.json", [{**f.model_dump(mode="json"), "sha256": digest(run / f.imagePath),
                                     "sourceFrameIndex": int(f.id.split("_")[1]),
                                     "orientation": "decoded upright pixels; metadata rotation handled by OpenCV"}
                                    for f in images])
    finally:
        capture.release()

    analysis = AnalysisService(pose_service=detector, backend_dir=run)
    reports = ReportService(backend_dir=run)
    exact, neighbors = [], []
    with local_api(storage, analysis=analysis, reports=reports) as url:
        def measure(label, selected_indices):
            nonlocal fit
            status, _ = http_json(url + f"/fits/{fit.id}/selected-frames", {
                role + "FrameId": f"source_{index:04d}" for role, index in selected_indices.items()})
            fit = storage.get_fit_session(fit.id)
            # Force fresh detection, even for identical selected frame IDs.
            storage.attach_pose_results(fit, [])
            detector.observations.clear()
            analyze_status, _ = http_json(url + f"/fits/{fit.id}/analyze", {})
            report_status, result = http_json(url + f"/fits/{fit.id}/report")
            record = {"label": label, "selectedIndices": selected_indices,
                      "http": {"select": status, "analyze": analyze_status, "report": report_status},
                      "rawDetections": list(detector.observations),
                      "selectedPoses": [p.model_dump(mode="json") for p in storage.get_pose_results(fit.id)],
                      "report": result}
            write(run / (label + ".json"), record)
            print(json.dumps({"label": label, "values": {name: result["measurements"][name]["value"] for name in NAMES}}), flush=True)
            return record

        for repeat in range(args.repeats):
            exact.append(measure(f"exact-{repeat + 1}", selected))
        # Change one manually selected role at a time, keeping the other roles fixed.
        for role in selected:
            for delta in (-1, 1):
                changed = {**selected, role: selected[role] + delta}
                neighbors.append(measure(f"neighbor-{role}-{delta:+d}", changed))
    first = exact[0]
    output = {
        "identity": identity, "baseline": summary(first["report"]),
        "exactFrameRepetitions": {
            "count": len(exact),
            "sameImageHashes": all([d["imageSha256"] for d in row["rawDetections"]] ==
                                   [d["imageSha256"] for d in first["rawDetections"]] for row in exact),
            "maxRawCoordinateDelta": max(abs(d["landmarks"][name][axis] - ref["landmarks"][name][axis])
                for row in exact for d, ref in zip(row["rawDetections"], first["rawDetections"])
                for name in d["landmarks"] for axis in ("x", "y", "z", "visibility", "presence")),
            "angleSpreadsDegrees": {name: max(row["report"]["measurements"][name]["value"] for row in exact)
                - min(row["report"]["measurements"][name]["value"] for row in exact) for name in NAMES}},
        "neighboringFrameSelections": [
            {"label": row["label"], "selectedIndices": row["selectedIndices"],
             "result": summary(row["report"]),
             "deltaDegrees": {name: round(row["report"]["measurements"][name]["value"]
                 - first["report"]["measurements"][name]["value"], 4) for name in NAMES}}
            for row in neighbors],
        "limitations": ["One recording and model/runtime; 3 repeats do not establish universal determinism",
                        "Neighbors measure phase/image sensitivity, not engine randomness",
                        "No manual annotations, anatomical accuracy or validated fitting outcome",
                        "No browser upload, codec matrix, R2 or full-video analysis"],
    }
    write(run / "summary.json", output)
    print(f"Private baseline saved to {run}", flush=True)


if __name__ == "__main__":
    main()
