import math
from datetime import UTC, datetime

from app.schemas import ExtractedFrame, FitSession, PoseLandmark, PoseResult

BOTTOM_FRAME_ID = "frame_001"
TOP_FRAME_ID = "frame_002"
STABLE_FRAME_ID = "frame_003"


def make_fit_session(bike_type: str = "road") -> FitSession:
    now = datetime.now(UTC)
    return FitSession(
        id="fit_test",
        bikeType=bike_type,
        goal="balanced",
        status="frames_selected",
        createdAt=now,
        updatedAt=now,
    )


def make_frames(dims: dict[str, tuple[int, int]] | None = None) -> list[ExtractedFrame]:
    now = datetime.now(UTC)
    frames = []
    for index in range(1, 4):
        frame_id = f"frame_{index:03d}"
        width, height = (dims or {}).get(frame_id, (1000, 1000))
        frames.append(
            ExtractedFrame(
                id=frame_id,
                timestampSeconds=float(index),
                imagePath=f"uploads/fit_test/frames/{frame_id}.jpg",
                imageUrl=f"/static/fits/fit_test/frames/{frame_id}.jpg",
                width=width,
                height=height,
                createdAt=now,
            )
        )
    return frames


def make_pose_result(
    frame_type: str,
    frame_id: str,
    landmarks: dict[str, tuple[float, float]],
    confidence: float = 0.95,
    visibility: dict[str, float] | None = None,
    valid: bool = True,
    warnings: list[str] | None = None,
    selected_side: str | None = "left",
    analysis_version: str | None = None,
) -> PoseResult:
    now = datetime.now(UTC)
    visibility_by_name = visibility or {}
    # Fit synthetic unit-length limb vectors inside a square image.
    if any(not 0 <= coordinate <= 1 for point in landmarks.values() for coordinate in point):
        landmarks = {name: (0.25 + x / 4, 0.25 + y / 4) for name, (x, y) in landmarks.items()}
    return PoseResult(
        id=f"pose_{frame_type}_{frame_id}",
        fitSessionId="fit_test",
        frameId=frame_id,
        frameType=frame_type,
        modelName="test",
        landmarks=[
            PoseLandmark(
                name=name,
                x=point[0],
                y=point[1],
                z=None,
                visibility=visibility_by_name.get(name, confidence),
                presence=visibility_by_name.get(name, confidence),
            )
            for name, point in landmarks.items()
        ],
        averageConfidence=confidence,
        valid=valid,
        warnings=warnings or [],
        selectedSide=selected_side,
        analysisVersion=analysis_version,
        overlayImageUrl=f"/static/fits/fit_test/overlays/{frame_id}.jpg",
        createdAt=now,
    )


def bottom_landmarks(knee_angle: float = 145.0) -> dict[str, tuple[float, float]]:
    """Hip above knee, ankle placed so the hip-knee-ankle angle equals knee_angle."""
    theta = math.radians(knee_angle)
    return {
        "shoulder": (0.2, 0.2),
        "elbow": (0.35, 0.3),
        "wrist": (0.5, 0.4),
        "hip": (0.0, 0.0),
        "knee": (0.0, 1.0),
        "ankle": (math.sin(theta), 1.0 - math.cos(theta)),
    }


def top_landmarks(hip_angle: float = 60.0) -> dict[str, tuple[float, float]]:
    """Shoulder above hip, knee placed so the shoulder-hip-knee angle equals hip_angle."""
    theta = math.radians(hip_angle)
    return {
        "shoulder": (0.5, -0.5),
        "elbow": (0.8, -0.4),
        "wrist": (1.1, -0.3),
        "hip": (0.5, 0.5),
        "knee": (0.5 + math.sin(theta), 0.5 - math.cos(theta)),
        "ankle": (0.7, 1.5),
    }


def stable_landmarks(torso_angle: float = 30.0) -> dict[str, tuple[float, float]]:
    """Rider torso raised torso_angle above horizontal.

    The elbow is perpendicular to the torso line at the shoulder and the wrist
    perpendicular to the upper arm at the elbow, so shoulderAngle and
    elbowAngle stay at exactly 90 degrees for any torso_angle.
    """
    theta = math.radians(torso_angle)
    hip = (0.0, 1.0)
    shoulder = (hip[0] + math.cos(theta), hip[1] - math.sin(theta))
    elbow = (shoulder[0] + 0.4 * math.sin(theta), shoulder[1] + 0.4 * math.cos(theta))
    wrist = (elbow[0] + 0.4 * math.cos(theta), elbow[1] - 0.4 * math.sin(theta))
    return {
        "shoulder": shoulder,
        "elbow": elbow,
        "wrist": wrist,
        "hip": hip,
        "knee": (0.2, 1.6),
        "ankle": (0.25, 2.0),
    }


def make_pose_results(
    bottom: dict[str, tuple[float, float]] | None = None,
    top: dict[str, tuple[float, float]] | None = None,
    stable: dict[str, tuple[float, float]] | None = None,
    bottom_visibility: dict[str, float] | None = None,
    top_visibility: dict[str, float] | None = None,
    stable_visibility: dict[str, float] | None = None,
) -> list[PoseResult]:
    return [
        make_pose_result(
            "bottom",
            BOTTOM_FRAME_ID,
            bottom if bottom is not None else bottom_landmarks(),
            visibility=bottom_visibility,
        ),
        make_pose_result(
            "top",
            TOP_FRAME_ID,
            top if top is not None else top_landmarks(),
            visibility=top_visibility,
        ),
        make_pose_result(
            "stable",
            STABLE_FRAME_ID,
            stable if stable is not None else stable_landmarks(),
            visibility=stable_visibility,
        ),
    ]
