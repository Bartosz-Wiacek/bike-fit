from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

REQUIRED_SIDE_LANDMARKS = ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
SIDE_PREFIXES = ("left", "right")
LOW_CONFIDENCE_THRESHOLD = 0.6
BOTH_SIDES_LOW_CONFIDENCE = "BOTH_SIDES_LOW_CONFIDENCE"


@dataclass(frozen=True)
class SideSelection:
    side: Literal["left", "right"] | None
    leftConfidence: float
    rightConfidence: float
    warnings: list[str]


def select_session_side(
    frame_visibilities: Sequence[Mapping[str, float]],
) -> SideSelection:
    """Choose one visible body side for a whole recording session.

    Each item maps landmark names (e.g. "left_hip") to visibility. Frames
    without detections must be passed as empty mappings; they are excluded
    from the averages. A required landmark missing from a frame counts as
    0.0 visibility so an undetected side cannot win on partial data.
    """
    detected_frames = [frame for frame in frame_visibilities if frame]
    left_confidence = _side_confidence("left", detected_frames)
    right_confidence = _side_confidence("right", detected_frames)

    if not detected_frames:
        return SideSelection(side=None, leftConfidence=0.0, rightConfidence=0.0, warnings=[])

    best_confidence = max(left_confidence, right_confidence)
    if best_confidence <= 0:
        return SideSelection(
            side=None,
            leftConfidence=left_confidence,
            rightConfidence=right_confidence,
            warnings=[BOTH_SIDES_LOW_CONFIDENCE],
        )

    return SideSelection(
        side="left" if left_confidence >= right_confidence else "right",
        leftConfidence=left_confidence,
        rightConfidence=right_confidence,
        warnings=[BOTH_SIDES_LOW_CONFIDENCE] if best_confidence < LOW_CONFIDENCE_THRESHOLD else [],
    )


def _side_confidence(side: str, detected_frames: Sequence[Mapping[str, float]]) -> float:
    if not detected_frames:
        return 0.0

    visibilities = [
        frame.get(f"{side}_{landmark_name}", 0.0)
        for frame in detected_frames
        for landmark_name in REQUIRED_SIDE_LANDMARKS
    ]
    return sum(visibilities) / len(visibilities)


def landmark_confidence(visibility: float | None, presence: float | None) -> float:
    """Conservative score for models that supply both fields."""
    if visibility is None or not 0 <= visibility <= 1:
        return 0.0
    if presence is None:
        return visibility
    return min(visibility, presence) if 0 <= presence <= 1 else 0.0
