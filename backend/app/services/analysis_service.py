from datetime import UTC, datetime
from pathlib import Path

from app.api.errors import APIErrorException
from app.schemas import ExtractedFrame, FitSession, FrameType, PoseLandmark, PoseResult
from app.services.pose_service import PoseDetectionError, PoseService
from app.services.side_selection import SideSelection, select_session_side

# Bump whenever angle, side-selection, or confidence logic changes so cached
# pose results from an older engine are re-analyzed instead of reused.
ANALYSIS_VERSION = "0.2.0"


class AnalysisService:
    def __init__(
        self,
        pose_service: PoseService | None = None,
        backend_dir: Path | None = None,
    ):
        self.pose_service = pose_service or PoseService()
        self.backend_dir = backend_dir or Path(__file__).resolve().parents[2]

    def analyze_selected_frames(
        self,
        fit_session: FitSession,
        frames: list[ExtractedFrame],
    ) -> list[PoseResult]:
        if fit_session.selectedFrames is None:
            raise APIErrorException(
                code="SELECTED_FRAMES_MISSING",
                message="Selected frames are required before running pose analysis.",
                status_code=400,
                details={"fitId": fit_session.id},
            )

        frame_by_id = {frame.id: frame for frame in frames}
        selected_frame_ids: dict[FrameType, str] = {
            "bottom": fit_session.selectedFrames.bottom,
            "top": fit_session.selectedFrames.top,
            "stable": fit_session.selectedFrames.stable,
        }
        missing_frame_ids = {
            frame_type: frame_id
            for frame_type, frame_id in selected_frame_ids.items()
            if frame_id not in frame_by_id
        }
        if missing_frame_ids:
            raise APIErrorException(
                code="SELECTED_FRAMES_MISSING",
                message="One or more selected frame IDs do not exist for this fit session.",
                status_code=400,
                details={"fitId": fit_session.id, "missingFrameIds": missing_frame_ids},
            )

        image_paths: dict[FrameType, Path] = {}
        detected_landmarks: dict[FrameType, dict[str, PoseLandmark]] = {}
        for frame_type, frame_id in selected_frame_ids.items():
            frame = frame_by_id[frame_id]
            image_path = self._frame_image_path(fit_session, frame)
            image_paths[frame_type] = image_path
            try:
                detected_landmarks[frame_type] = self.pose_service.detect_landmarks(image_path)
            except PoseDetectionError as exc:
                raise APIErrorException(
                    code="POSE_DETECTION_FAILED",
                    message="Pose detection could not run for a selected frame.",
                    status_code=400,
                    details={"fitId": fit_session.id, "frameId": frame.id, "reason": str(exc)},
                ) from exc

        # One camera records the whole session, so one body side is chosen
        # across all selected frames instead of per frame.
        side_selection = select_session_side(
            [
                self.pose_service.visibility_map(detected_landmarks[frame_type])
                for frame_type in selected_frame_ids
            ]
        )

        now = datetime.now(UTC)
        return [
            self._build_pose_result(
                fit_session=fit_session,
                frame=frame_by_id[frame_id],
                frame_type=frame_type,
                landmarks=detected_landmarks[frame_type],
                image_path=image_paths[frame_type],
                side_selection=side_selection,
                created_at=now,
            )
            for frame_type, frame_id in selected_frame_ids.items()
        ]

    def _frame_image_path(self, fit_session: FitSession, frame: ExtractedFrame) -> Path:
        if frame.imagePath is None:
            raise APIErrorException(
                code="ANALYSIS_FAILED",
                message="Selected frame is missing an image path.",
                status_code=500,
                details={"fitId": fit_session.id, "frameId": frame.id},
            )

        image_path = self.backend_dir / frame.imagePath
        if not image_path.exists():
            raise APIErrorException(
                code="ANALYSIS_FAILED",
                message="Selected frame image file was not found.",
                status_code=500,
                details={"fitId": fit_session.id, "frameId": frame.id},
            )

        return image_path

    def _build_pose_result(
        self,
        fit_session: FitSession,
        frame: ExtractedFrame,
        frame_type: FrameType,
        landmarks: dict[str, PoseLandmark],
        image_path: Path,
        side_selection: SideSelection,
        created_at: datetime,
    ) -> PoseResult:
        overlay_filename = f"{frame.id}.jpg"
        overlay_path = self.backend_dir / "uploads" / fit_session.id / "overlays" / overlay_filename
        overlay_image_url = f"/static/fits/{fit_session.id}/overlays/{overlay_filename}"

        detection_result = self.pose_service.compose_result(
            image_path,
            landmarks,
            side_selection.side,
            overlay_path=overlay_path,
        )
        side_warnings = side_selection.warnings if landmarks else []

        overlay_image_path = None
        if detection_result.overlayImagePath is not None:
            overlay_image_path = str(Path(detection_result.overlayImagePath).relative_to(self.backend_dir))

        return PoseResult(
            id=f"pose_{frame_type}_{frame.id}",
            fitSessionId=fit_session.id,
            frameId=frame.id,
            frameType=frame_type,
            modelName="mediapipe-pose-landmarker",
            landmarks=[
                PoseLandmark(
                    name=landmark.name,
                    x=landmark.x,
                    y=landmark.y,
                    z=landmark.z,
                    visibility=landmark.visibility,
                    presence=landmark.presence,
                )
                for landmark in detection_result.selectedLandmarks.values()
            ],
            averageConfidence=round(detection_result.averageConfidence, 6),
            valid=detection_result.valid and not side_warnings,
            warnings=detection_result.warnings + side_warnings,
            selectedSide=detection_result.selectedSide,
            analysisVersion=ANALYSIS_VERSION,
            overlayImagePath=overlay_image_path,
            overlayImageUrl=overlay_image_url if overlay_image_path is not None else None,
            createdAt=created_at,
        )
