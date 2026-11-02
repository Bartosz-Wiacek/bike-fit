"""Diagnostic-only dense phase coverage; no product pipeline changes."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np

from app.services.pose_service import PoseService
from app.services.side_selection import select_session_side
from app.services import angle_service

ROOT = Path(__file__).resolve().parent / "user-video" / "dense"
FRAMES = ROOT / "frames"
FRAMES.mkdir(parents=True, exist_ok=True)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path, help="Local recording for the diagnosed 2.7–3.7s window.")
SOURCE = parser.parse_args().source.expanduser().resolve(strict=True)
capture = cv2.VideoCapture(str(SOURCE))
fps = capture.get(cv2.CAP_PROP_FPS)
indices = list(range(round(2.7 * fps), round(3.7 * fps) + 1, 2))
records = []
for index in indices:
    capture.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, image = capture.read()
    if not ok:
        continue
    filename = f"dense_{index:04d}.jpg"
    cv2.imwrite(str(FRAMES / filename), image)
    h, w = image.shape[:2]
    records.append({"frameId": f"dense_{index:04d}", "frameIndex": index,
                    "timestampSeconds": index / fps, "imagePath": str(FRAMES / filename),
                    "width": w, "height": h})
capture.release()
(ROOT / "extracted-frames.json").write_text(json.dumps(records, indent=2))
tw, th, ch = 270, 480, 35
sheet = np.full((((len(records) + 5) // 6) * (th + ch), 6 * tw, 3), 248, np.uint8)
for i, record in enumerate(records):
    image = cv2.imread(record["imagePath"])
    thumb = cv2.resize(image, (tw, th))
    x, y = i % 6 * tw, i // 6 * (th + ch)
    sheet[y:y+th, x:x+tw] = thumb
    cv2.putText(sheet, f"{record['frameId']} {record['timestampSeconds']:.3f}s", (x+5,y+th+23),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20,20,20), 1, cv2.LINE_AA)
cv2.imwrite(str(ROOT / "contact-sheet.jpg"), sheet)
print(f"Dense frames/contact sheet ready: {len(records)} records", flush=True)
service = PoseService()
for record in records:
    try:
        landmarks = service.detect_landmarks(record["imagePath"])
        selection = select_session_side([service.visibility_map(landmarks)])
        record["sideSelectionPerFrame"] = asdict(selection)
        record["landmarks"] = {name: asdict(value) for name,value in landmarks.items()}
        record["anglesBySide"] = {}
        for side in ["left", "right"]:
            points = {name: (landmarks[f"{side}_{name}"].x * record["width"],
                            landmarks[f"{side}_{name}"].y * record["height"])
                      for name in ["shoulder","elbow","wrist","hip","knee","ankle"]
                      if f"{side}_{name}" in landmarks}
            angles = {}
            for name in ["kneeAngleBottom","hipAngleTop","torsoAngle","shoulderAngle","elbowAngle"]:
                try:
                    angles[name] = round(getattr(angle_service,name)(points),3)
                except Exception as exc:
                    angles[name] = {"error":str(exc)}
            record["anglesBySide"][side] = angles
    except Exception as exc:
        record["error"] = {"type":type(exc).__name__, "message":str(exc)}
    print(json.dumps({k:record.get(k) for k in ["frameId","timestampSeconds","anglesBySide","error"]}),flush=True)
    (ROOT / "candidate-poses.json").write_text(json.dumps(records,indent=2))
print("Done",flush=True)
