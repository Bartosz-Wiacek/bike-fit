import math
import os
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

from app.services.image_file_service import write_image_atomic
from app.services.side_selection import (
    LOW_CONFIDENCE_THRESHOLD,
    REQUIRED_SIDE_LANDMARKS,
    landmark_confidence,
    select_session_side,
)

SKELETON_CONNECTIONS = (
    ("shoulder", "elbow"),
    ("elbow", "wrist"),
    ("shoulder", "hip"),
    ("hip", "knee"),
    ("knee", "ankle"),
)
POSE_LANDMARK_NAMES = (
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
)


@dataclass(frozen=True)
class PoseLandmark:
    name: str
    x: float
    y: float
    z: float | None
    visibility: float | None
    presence: float | None


@dataclass(frozen=True)
class PoseDetectionResult:
    selectedSide: str | None
    landmarks: list[PoseLandmark]
    selectedLandmarks: dict[str, PoseLandmark]
    averageConfidence: float
    valid: bool
    warnings: list[str]
    overlayImagePath: str | None = None


class PoseDetectionError(RuntimeError):
    pass


class PoseService:
    def __init__(
        self,
        model_path: str | Path | None = None,
        min_detection_confidence: float = 0.5,
    ):
        self.min_detection_confidence = min_detection_confidence
        backend_dir = Path(__file__).resolve().parents[2]
        configured_model_path = model_path or os.getenv("MEDIAPIPE_POSE_MODEL_PATH")
        self.model_path = (
            Path(configured_model_path)
            if configured_model_path
            else backend_dir / "models" / "pose_landmarker_full.task"
        )

    def detect_pose(
        self,
        image_path: str | Path,
        overlay_path: str | Path | None = None,
    ) -> PoseDetectionResult:
        landmarks = self.detect_landmarks(image_path)
        selected_side = self._select_visible_side(landmarks)
        return self.compose_result(image_path, landmarks, selected_side, overlay_path=overlay_path)

    def detect_landmarks(self, image_path: str | Path) -> dict[str, PoseLandmark]:
        image_path = Path(image_path)
        image_bgr = cv2.imread(str(image_path))
        if image_bgr is None:
            raise PoseDetectionError(f"Could not read image: {image_path}")

        if not self.model_path.exists():
            raise PoseDetectionError(
                "MediaPipe Pose Landmarker model file is missing. "
                f"Place it at {self.model_path} or set MEDIAPIPE_POSE_MODEL_PATH."
            )

        image = mp.Image.create_from_file(str(image_path))
        options = PoseLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=str(self.model_path),
                delegate=BaseOptions.Delegate.CPU,
            ),
            running_mode=RunningMode.IMAGE,
            min_pose_detection_confidence=self.min_detection_confidence,
        )
        with PoseLandmarker.create_from_options(options) as landmarker:
            result = landmarker.detect(image)

        if not result.pose_landmarks:
            return {}

        return self._normalize_landmarks(result.pose_landmarks[0])

    def compose_result(
        self,
        image_path: str | Path,
        landmarks: dict[str, PoseLandmark],
        selected_side: str | None,
        overlay_path: str | Path | None = None,
    ) -> PoseDetectionResult:
        if not landmarks:
            return PoseDetectionResult(
                selectedSide=None,
                landmarks=[],
                selectedLandmarks={},
                averageConfidence=0.0,
                valid=False,
                warnings=["POSE_DETECTION_FAILED"],
                overlayImagePath=None,
            )

        selected_landmarks = self._generic_side_landmarks(landmarks, selected_side)
        average_confidence = self._average_confidence(selected_landmarks.values())
        warnings = self._warnings(selected_landmarks)

        written_overlay_path = None
        if overlay_path is not None:
            image_bgr = cv2.imread(str(Path(image_path)))
            if image_bgr is not None:
                written_overlay_path = self._write_overlay(
                    image_bgr=image_bgr,
                    selected_landmarks=selected_landmarks,
                    overlay_path=Path(overlay_path),
                )

        return PoseDetectionResult(
            selectedSide=selected_side,
            landmarks=list(landmarks.values()),
            selectedLandmarks=selected_landmarks,
            averageConfidence=average_confidence,
            valid=not warnings,
            warnings=warnings,
            overlayImagePath=written_overlay_path,
        )

    def visibility_map(self, landmarks: dict[str, PoseLandmark]) -> dict[str, float]:
        return {name: landmark_confidence(landmark.visibility, landmark.presence) for name, landmark in landmarks.items()}

    def _normalize_landmarks(self, raw_landmarks) -> dict[str, PoseLandmark]:
        landmarks: dict[str, PoseLandmark] = {}
        for index, raw_landmark in enumerate(raw_landmarks):
            if not (0 <= raw_landmark.x <= 1 and 0 <= raw_landmark.y <= 1 and math.isfinite(raw_landmark.z)):
                continue
            visibility = getattr(raw_landmark, "visibility", None)
            presence = getattr(raw_landmark, "presence", None)
            if any(score is not None and not 0 <= score <= 1 for score in (visibility, presence)):
                continue
            name = POSE_LANDMARK_NAMES[index] if index < len(POSE_LANDMARK_NAMES) else f"landmark_{index}"
            landmarks[name] = PoseLandmark(
                name=name,
                x=float(raw_landmark.x),
                y=float(raw_landmark.y),
                z=float(raw_landmark.z),
                visibility=visibility,
                presence=presence,
            )

        return landmarks

    def _select_visible_side(self, landmarks: dict[str, PoseLandmark]) -> str | None:
        return select_session_side([self.visibility_map(landmarks)]).side

    def _generic_side_landmarks(
        self,
        landmarks: dict[str, PoseLandmark],
        selected_side: str | None,
    ) -> dict[str, PoseLandmark]:
        if selected_side is None:
            return {}

        selected_landmarks: dict[str, PoseLandmark] = {}
        for landmark_name in REQUIRED_SIDE_LANDMARKS:
            source_name = f"{selected_side}_{landmark_name}"
            if source_name in landmarks:
                source = landmarks[source_name]
                selected_landmarks[landmark_name] = PoseLandmark(
                    name=landmark_name,
                    x=source.x,
                    y=source.y,
                    z=source.z,
                    visibility=source.visibility,
                    presence=source.presence,
                )

        return selected_landmarks

    def _average_confidence(self, landmarks) -> float:
        confidences = [
            landmark_confidence(landmark.visibility, landmark.presence)
            for landmark in landmarks
        ]
        if not confidences:
            return 0.0

        return sum(confidences) / len(confidences)

    def _warnings(self, selected_landmarks: dict[str, PoseLandmark]) -> list[str]:
        warnings: list[str] = []
        missing = [
            landmark_name
            for landmark_name in REQUIRED_SIDE_LANDMARKS
            if landmark_name not in selected_landmarks
        ]
        if missing:
            warnings.append(f"MISSING_LANDMARKS:{','.join(missing)}")

        low_confidence = [
            landmark_name
            for landmark_name, landmark in selected_landmarks.items()
            if (landmark_confidence(landmark.visibility, landmark.presence)) < LOW_CONFIDENCE_THRESHOLD
        ]
        if low_confidence:
            warnings.append(f"LOW_LANDMARK_CONFIDENCE:{','.join(low_confidence)}")

        return warnings

    def _write_overlay(
        self,
        image_bgr,
        selected_landmarks: dict[str, PoseLandmark],
        overlay_path: Path,
    ) -> str | None:
        if not selected_landmarks:
            return None

        height, width = image_bgr.shape[:2]
        output = image_bgr.copy()

        for start_name, end_name in SKELETON_CONNECTIONS:
            start = selected_landmarks.get(start_name)
            end = selected_landmarks.get(end_name)
            if start is None or end is None:
                continue

            cv2.line(
                output,
                self._pixel_point(start, width, height),
                self._pixel_point(end, width, height),
                (45, 106, 190),
                3,
            )

        for landmark in selected_landmarks.values():
            cv2.circle(
                output,
                self._pixel_point(landmark, width, height),
                5,
                (255, 255, 255),
                -1,
            )
            cv2.circle(
                output,
                self._pixel_point(landmark, width, height),
                5,
                (45, 106, 190),
                2,
            )

        if not write_image_atomic(overlay_path, output):
            return None

        return str(overlay_path)

    def _pixel_point(self, landmark: PoseLandmark, width: int, height: int) -> tuple[int, int]:
        x = min(max(landmark.x, 0.0), 1.0)
        y = min(max(landmark.y, 0.0), 1.0)
        return min(int(x * width), width - 1), min(int(y * height), height - 1)
