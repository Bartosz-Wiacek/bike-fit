"""Local-only diagnostic extraction and per-candidate pose inference.

This intentionally inspects all 24 candidates for diagnosis; it does not change
the app's MVP behavior of running three independently selected IMAGE inputs.
"""
import argparse
import hashlib
import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np

from app.schemas import FitSession
from app.services.frame_service import FrameService
from app.services.pose_service import PoseService
from app.services.side_selection import select_session_side
from app.services import angle_service
from app.services.video_service import VideoService


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "user-video"
FRAMES = OUT / "frames"
FRAMES.mkdir(parents=True, exist_ok=True)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path, help="Local source recording; read in place.")
SOURCE = parser.parse_args().source.expanduser().resolve(strict=True)


def write_json(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2))


def contact_sheet(frames):
    width, height, caption = 480, 270, 36
    sheet = np.full((6 * (height + caption), 4 * width, 3), 248, np.uint8)
    for i, frame in enumerate(frames):
        image = cv2.imread(frame.imagePath)
        ih, iw = image.shape[:2]
        scale = min(width / iw, height / ih)
        image = cv2.resize(image, (round(iw * scale), round(ih * scale)))
        ox, oy = (i % 4) * width, (i // 4) * (height + caption)
        dx, dy = (width - image.shape[1]) // 2, (height - image.shape[0]) // 2
        sheet[oy + dy:oy + dy + image.shape[0], ox + dx:ox + dx + image.shape[1]] = image
        cv2.putText(sheet, f"{frame.id}  {frame.timestampSeconds:.3f}s", (ox + 8, oy + height + 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.63, (20, 20, 20), 1, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "contact-sheet.jpg"), sheet)


capture = cv2.VideoCapture(str(SOURCE))
metadata = {"python": platform.python_version(), "opencv": cv2.__version__,
            "sourcePath": str(SOURCE), "sizeBytes": SOURCE.stat().st_size,
            "sourceSha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "videoServiceMetadata": VideoService(upload_dir=OUT)._extract_metadata(SOURCE),
            "opencvProperties": {name: capture.get(prop) for name, prop in [
                ("fps", cv2.CAP_PROP_FPS), ("frameCount", cv2.CAP_PROP_FRAME_COUNT),
                ("width", cv2.CAP_PROP_FRAME_WIDTH), ("height", cv2.CAP_PROP_FRAME_HEIGHT),
                ("orientationMeta", cv2.CAP_PROP_ORIENTATION_META),
                ("orientationAuto", cv2.CAP_PROP_ORIENTATION_AUTO)]}}
capture.release()
write_json("metadata.json", metadata)
print(json.dumps(metadata), flush=True)
now = datetime.now(UTC)
session = FitSession(id="fit_diagnostic_user_video", bikeType="road", goal="balanced",
                     status="video_uploaded", createdAt=now, updatedAt=now)
frames = FrameService()._extract_frames(
    fit_session=session, frame_count=24, video_path=SOURCE, output_dir=FRAMES,
    stored_path=lambda filename: str(FRAMES / filename),
    image_url=lambda filename: f"diagnostic-local/{filename}")
write_json("extracted-frames.json", [f.model_dump(mode="json") for f in frames])
contact_sheet(frames)
print(f"Contact sheet ready: {OUT / 'contact-sheet.jpg'}", flush=True)

service = PoseService()
metadata["modelPath"] = str(service.model_path)
metadata["modelSha256"] = hashlib.sha256(service.model_path.read_bytes()).hexdigest()
write_json("metadata.json", metadata)
records = []
for frame in frames:
    record = {"frameId": frame.id, "timestampSeconds": frame.timestampSeconds,
              "width": frame.width, "height": frame.height}
    try:
        landmarks = service.detect_landmarks(frame.imagePath)
        selection = select_session_side([service.visibility_map(landmarks)])
        record["sideSelectionPerFrame"] = asdict(selection)
        record["landmarks"] = {name: asdict(value) for name, value in landmarks.items()}
        record["anglesBySide"] = {}
        for side in ["left", "right"]:
            points = {name: (landmarks[f"{side}_{name}"].x * frame.width,
                             landmarks[f"{side}_{name}"].y * frame.height)
                      for name in ["shoulder", "elbow", "wrist", "hip", "knee", "ankle"]
                      if f"{side}_{name}" in landmarks}
            angles = {}
            for name in ["kneeAngleBottom", "hipAngleTop", "torsoAngle", "shoulderAngle", "elbowAngle"]:
                try:
                    angles[name] = round(getattr(angle_service, name)(points), 3)
                except Exception as exc:
                    angles[name] = {"error": str(exc)}
            record["anglesBySide"][side] = angles
    except Exception as exc:
        record["error"] = {"type": type(exc).__name__, "message": str(exc)}
    records.append(record)
    write_json("candidate-poses.json", records)
    print(json.dumps({k: record.get(k) for k in ["frameId", "sideSelectionPerFrame", "anglesBySide", "error"]}), flush=True)
print("Done", flush=True)
