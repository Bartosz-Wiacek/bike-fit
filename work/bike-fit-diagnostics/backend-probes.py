"""Diagnostic probes only; synthetic points, not a cycling accuracy validation.

Run from backend with PYTHONPATH=. .venv/bin/python ../work/bike-fit-diagnostics/backend-probes.py
"""
import json
from pathlib import Path

from app.services.pose_service import PoseLandmark as DetectedLandmark, PoseService
from app.services.report_service import ReportService
from app.services.side_selection import select_session_side
from tests.factories import bottom_landmarks, make_fit_session, make_frames, make_pose_results, top_landmarks


def report(poses, fit=None):
    # Factory frames carry no actual files and no dimensions. Geometry is unit
    # coordinates by construction; these probes test rule propagation only.
    return ReportService().build_report(fit or make_fit_session(), make_frames(), poses)


def summary(result):
    return {
        "summary": result.summary.model_dump(),
        "knee": result.measurements.kneeAngleBottom.model_dump(),
        "hip": result.measurements.hipAngleTop.model_dump(),
        "warnings": [w.model_dump() for w in result.warnings],
        "recommendations": [r.model_dump(mode="json", exclude={"createdAt", "id", "fitSessionId"}) for r in result.recommendations],
    }


output = {}
output["low_visibility_134_knee"] = summary(report(make_pose_results(
    bottom=bottom_landmarks(134), bottom_visibility={"ankle": 0.1}
)))
poses = make_pose_results()
poses[0] = poses[0].model_copy(update={"landmarks": [
    p.model_copy(update={"presence": 0.01}) for p in poses[0].landmarks
]})
output["high_visibility_low_presence"] = summary(report(poses))

poses = make_pose_results()
poses[0] = poses[0].model_copy(update={"landmarks": [
    p for p in poses[0].landmarks if p.name != "ankle"
]})
output["missing_ankle"] = summary(report(poses))
output["high_visibility_45_knee"] = summary(report(make_pose_results(bottom=bottom_landmarks(45))))

# A globally chosen side is used even when the other side wins in one frame.
frames = []
for l, r in [(0.9, 0.3), (0.9, 0.3), (0.2, 0.95)]:
    frames.append({f"{side}_{name}": confidence for side, confidence in [("left", l), ("right", r)]
                   for name in ["shoulder", "elbow", "wrist", "hip", "knee", "ankle"]})
selection = select_session_side(frames)
output["global_side"] = {"selectedSide": selection.side, "leftConfidence": selection.leftConfidence,
                         "rightConfidence": selection.rightConfidence, "warnings": selection.warnings}

goals = []
for goal in ["comfort", "balanced", "performance"]:
    result = report(make_pose_results(), make_fit_session().model_copy(update={"goal": goal}))
    goals.append({"goal": goal, "measurementValues": {
        name: getattr(result.measurements, name).model_dump() for name in ["kneeAngleBottom", "hipAngleTop", "torsoAngle", "shoulderAngle", "elbowAngle"]
    }, "recommendations": [r.model_dump(exclude={"id", "fitSessionId", "createdAt"}) for r in result.recommendations]})
output["goals"] = goals

for bike in ["road", "triathlon_aero"]:
    output[f"hip_47_{bike}"] = summary(report(make_pose_results(top=top_landmarks(47)), make_fit_session(bike)))

# Translate synthetic geometry beyond image boundaries without changing angles.
# The report accepts it; drawing clamps x/y to the frame, so the drawn angle
# can cease to represent the numeric angle. No claim that MediaPipe produced it.
poses = make_pose_results()
poses[0] = poses[0].model_copy(update={"landmarks": [
    p.model_copy(update={"x": p.x + 2, "y": p.y + 2}) for p in poses[0].landmarks
]})
output["out_of_image_but_sane_angle"] = summary(report(poses))
output["out_of_image_but_sane_angle"]["overlayPoints"] = {
    p.name: ReportService()._pixel_point(p, 1920, 1080) for p in poses[0].landmarks
}

print(json.dumps(output, indent=2))
