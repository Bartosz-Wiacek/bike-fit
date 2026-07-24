import tempfile
from datetime import UTC, datetime
from math import atan2, isfinite
from pathlib import Path

import cv2

from app.schemas import (
    ExtractedFrame,
    FitMeasurement,
    FitReport,
    FitReportFrame,
    FitReportFrames,
    FitSession,
    MeasurementConfidence,
    MeasurementStatus,
    MeasurementValue,
    PoseLandmark,
    PoseResult,
    Recommendation,
    ReportSummary,
    ReportWarning,
    TargetRange,
)
from app.services import angle_service
from app.services.angle_service import InvalidAngleError
from app.services.image_file_service import write_image_atomic
from app.services.object_storage_service import ObjectStorageService
from app.services.side_selection import BOTH_SIDES_LOW_CONFIDENCE


ANGLE_COLOR = (69, 106, 182)
SKELETON_COLOR = (190, 106, 45)
POINT_COLOR = (45, 143, 91)
TEXT_COLOR = (20, 27, 23)
CONFIDENCE_HIGH = 0.8
CONFIDENCE_MEDIUM = 0.6
STARTER_WARNING = ReportWarning(
    code="STARTER_RANGES",
    message="Target ranges are starter MVP values and should be validated before relying on them.",
)
SANE_RANGES = {
    "kneeAngleBottom": (90, 180),
    "hipAngleTop": (20, 120),
    "torsoAngle": (0, 90),
    "shoulderAngle": (30, 160),
    "elbowAngle": (30, 180),
}
MEASUREMENT_LANDMARKS = {
    "kneeAngleBottom": ("hip", "knee", "ankle"),
    "hipAngleTop": ("shoulder", "hip", "knee"),
    "torsoAngle": ("hip", "shoulder"),
    "shoulderAngle": ("hip", "shoulder", "elbow"),
    "elbowAngle": ("shoulder", "elbow", "wrist"),
}
# First bucket whose threshold the value meets (>=) wins; None marks the
# very-aggressive catch-all. Labels follow docs/07-pose-analysis-spec.md.
TORSO_BUCKETS = {
    "road": (
        (35.0, "upright"),
        (25.0, "moderate"),
        (15.0, "aggressive"),
        (None, "very aggressive"),
    ),
    "triathlon_aero": (
        (25.0, "upright for aero"),
        (15.0, "moderate aero"),
        (8.0, "aggressive aero"),
        (None, "very aggressive aero"),
    ),
}
LOW_CONFIDENCE_NOTE = (
    "Landmark confidence was low for this measurement, "
    "so treat it as a tentative signal and consider recording again."
)
SKELETON_CONNECTIONS = (
    ("shoulder", "elbow"),
    ("elbow", "wrist"),
    ("shoulder", "hip"),
    ("hip", "knee"),
    ("knee", "ankle"),
)
BASE_OVERLAY_SIZE = 900


def bucket_confidence(min_visibility: float) -> MeasurementConfidence:
    if min_visibility >= CONFIDENCE_HIGH:
        return "high"
    if min_visibility >= CONFIDENCE_MEDIUM:
        return "medium"
    return "low"


class ReportService:
    def __init__(
        self,
        backend_dir: Path | None = None,
        object_storage: ObjectStorageService | None = None,
    ):
        self.backend_dir = backend_dir or Path(__file__).resolve().parents[2]
        self.object_storage = object_storage

    def build_report(
        self,
        fit_session: FitSession,
        frames: list[ExtractedFrame],
        pose_results: list[PoseResult],
    ) -> FitReport:
        now = datetime.now(UTC)
        pose_by_type = {result.frameType: result for result in pose_results}
        frame_by_id = {frame.id: frame for frame in frames}
        warnings = self._report_warnings(pose_results)

        measurements = FitMeasurement(
            id=f"measurements_{fit_session.id}",
            fitSessionId=fit_session.id,
            kneeAngleBottom=self._angle_measurement(
                name="kneeAngleBottom",
                frame_type="bottom",
                pose_result=pose_by_type.get("bottom"),
                target_range=(138, 150),
                calculator=angle_service.kneeAngleBottom,
                frame=self._frame_for(pose_by_type.get("bottom"), frame_by_id),
            ),
            hipAngleTop=self._angle_measurement(
                name="hipAngleTop",
                frame_type="top",
                pose_result=pose_by_type.get("top"),
                target_range=(45, 65) if fit_session.bikeType == "triathlon_aero" else (50, 70),
                calculator=angle_service.hipAngleTop,
                frame=self._frame_for(pose_by_type.get("top"), frame_by_id),
            ),
            torsoAngle=self._torso_measurement(
                pose_by_type.get("stable"),
                self._frame_for(pose_by_type.get("stable"), frame_by_id),
            ),
            shoulderAngle=self._angle_measurement(
                name="shoulderAngle",
                frame_type="stable",
                pose_result=pose_by_type.get("stable"),
                target_range=(75, 105),
                calculator=angle_service.shoulderAngle,
                frame=self._frame_for(pose_by_type.get("stable"), frame_by_id),
            ),
            elbowAngle=self._angle_measurement(
                name="elbowAngle",
                frame_type="stable",
                pose_result=pose_by_type.get("stable"),
                target_range=(80, 110),
                calculator=angle_service.elbowAngle,
                frame=self._frame_for(pose_by_type.get("stable"), frame_by_id),
            ),
            createdAt=now,
        )
        recommendations = self._recommendations(fit_session.id, measurements, fit_session.bikeType, now)
        summary = self._summary(measurements, pose_results, recommendations)
        self._write_angle_overlays(measurements, pose_by_type, frame_by_id)

        return FitReport(
            id=f"report_{fit_session.id}",
            fitId=fit_session.id,
            fitSessionId=fit_session.id,
            bikeType=fit_session.bikeType,
            goal=fit_session.goal,
            status="failed" if summary.status == "failed" else "completed",
            summaryStatus=summary.status,
            summaryMessage=summary.message,
            summary=summary,
            selectedSide=next((result.selectedSide for result in pose_results if result.selectedSide), None),
            measurements=measurements,
            recommendations=recommendations,
            warnings=warnings,
            frames=self._frames(pose_by_type, frame_by_id),
            createdAt=now,
        )

    def _angle_measurement(
        self,
        name: str,
        frame_type: str,
        pose_result: PoseResult | None,
        target_range: tuple[float, float],
        calculator,
        frame: ExtractedFrame | None,
    ) -> MeasurementValue:
        target_min, target_max = target_range
        if pose_result is None:
            return self._invalid_measurement(None, target_range)

        landmarks = self._landmark_points(pose_result.landmarks, frame)
        try:
            value = round(calculator(landmarks), 1)
        except (KeyError, InvalidAngleError):
            return self._invalid_measurement(pose_result.frameId, target_range)

        confidence = self._measurement_confidence(pose_result, MEASUREMENT_LANDMARKS[name])
        if not self._is_sane(name, value):
            return MeasurementValue(
                value=value,
                unit="degrees",
                frameId=pose_result.frameId,
                status="invalid",
                targetRange=TargetRange(min=target_min, max=target_max),
                targetMin=target_min,
                targetMax=target_max,
                confidence=confidence,
            )

        return MeasurementValue(
            value=value,
            unit="degrees",
            frameId=pose_result.frameId,
            status=self._range_status(value, target_min, target_max),
            targetRange=TargetRange(min=target_min, max=target_max),
            targetMin=target_min,
            targetMax=target_max,
            confidence=confidence,
        )

    def _torso_measurement(
        self,
        pose_result: PoseResult | None,
        frame: ExtractedFrame | None,
    ) -> MeasurementValue:
        if pose_result is None:
            return self._invalid_measurement(None, None)

        landmarks = self._landmark_points(pose_result.landmarks, frame)
        try:
            value = round(angle_service.torsoAngle(landmarks), 1)
        except (KeyError, InvalidAngleError):
            return self._invalid_measurement(pose_result.frameId, None)

        status: MeasurementStatus = "invalid" if not self._is_sane("torsoAngle", value) else "informational"
        return MeasurementValue(
            value=value,
            unit="degrees",
            frameId=pose_result.frameId,
            status=status,
            confidence=self._measurement_confidence(pose_result, MEASUREMENT_LANDMARKS["torsoAngle"]),
        )

    def _frame_for(
        self,
        pose_result: PoseResult | None,
        frame_by_id: dict[str, ExtractedFrame],
    ) -> ExtractedFrame | None:
        if pose_result is None:
            return None
        return frame_by_id.get(pose_result.frameId)

    def _invalid_measurement(
        self,
        frame_id: str | None,
        target_range: tuple[float, float] | None,
    ) -> MeasurementValue:
        target = TargetRange(min=target_range[0], max=target_range[1]) if target_range else None
        return MeasurementValue(
            value=0,
            unit="degrees",
            frameId=frame_id,
            status="invalid",
            targetRange=target,
            targetMin=target_range[0] if target_range else None,
            targetMax=target_range[1] if target_range else None,
            confidence="low",
        )

    def _recommendations(
        self,
        fit_id: str,
        measurements: FitMeasurement,
        bike_type: str,
        created_at: datetime,
    ) -> list[Recommendation]:
        recommendations: list[Recommendation] = []
        self._append_range_recommendation(
            recommendations,
            fit_id,
            "kneeAngleBottom",
            measurements.kneeAngleBottom,
            "saddle_height",
            below=(
                "Your knee angle is below the starter target range. Your saddle may be slightly too low.",
                "Try raising the saddle by 3 to 5 mm and record again.",
            ),
            above=(
                "Your knee angle is above the starter target range. Your saddle may be slightly too high.",
                "Try lowering the saddle by 3 to 5 mm and record again.",
            ),
            created_at=created_at,
        )
        self._append_range_recommendation(
            recommendations,
            fit_id,
            "hipAngleTop",
            measurements.hipAngleTop,
            "hip_closure",
            below=(
                "Your hip angle may be too closed for the starter target range.",
                "Consider a less aggressive position or review saddle and cockpit setup.",
            ),
            above=(
                "Your hip angle is relatively open compared with the starter target range.",
                "This may be comfortable, but may indicate a less aggressive position.",
            ),
            created_at=created_at,
        )
        self._append_range_recommendation(
            recommendations,
            fit_id,
            "shoulderAngle",
            measurements.shoulderAngle,
            "reach",
            below=(
                "Your shoulder angle is below the starter target range, which may indicate a cramped cockpit.",
                "Review handlebar or aero pad position.",
            ),
            above=(
                "Your shoulder angle is above the starter target range, which may indicate a long reach.",
                "Review cockpit distance and shoulder comfort.",
            ),
            created_at=created_at,
        )
        self._append_range_recommendation(
            recommendations,
            fit_id,
            "elbowAngle",
            measurements.elbowAngle,
            "elbow_position",
            below=(
                "Your elbow angle is below the starter target range and appears quite closed.",
                "Check whether the cockpit feels cramped.",
            ),
            above=(
                "Your elbow angle is above the starter target range and appears quite open.",
                "Check whether reach is too long or arm support feels unstable.",
            ),
            created_at=created_at,
        )
        torso_recommendation = self._torso_recommendation(
            fit_id,
            measurements.torsoAngle,
            bike_type,
            created_at,
        )
        if torso_recommendation is not None:
            recommendations.append(torso_recommendation)
        if any(self._is_low_confidence(measurement) for measurement in self._measurement_values(measurements)):
            recommendations.append(
                Recommendation(
                    id=f"rec_{fit_id}_recording_quality",
                    fitSessionId=fit_id,
                    area="recording_quality",
                    severity="low",
                    message="Some landmark confidence was low, so measurements may be less reliable.",
                    nextAction="Record again with a clear side view, stable lighting, and the full rider visible.",
                    relatedMeasurement=None,
                    createdAt=created_at,
                )
            )

        return recommendations

    def _append_range_recommendation(
        self,
        recommendations: list[Recommendation],
        fit_id: str,
        measurement_name: str,
        measurement: MeasurementValue,
        area: str,
        below: tuple[str, str],
        above: tuple[str, str],
        created_at: datetime,
    ) -> None:
        if measurement.status not in {"below_range", "above_range"}:
            return

        message, next_action = below if measurement.status == "below_range" else above
        # No strong recommendations from low-confidence data: keep the finding
        # tied to the measurement, but soften it and ask for a re-recording.
        low_confidence = self._is_low_confidence(measurement)
        if low_confidence:
            message = f"{message} {LOW_CONFIDENCE_NOTE}"
        recommendations.append(
            Recommendation(
                id=f"rec_{fit_id}_{measurement_name}",
                fitSessionId=fit_id,
                area=area,
                severity="low" if low_confidence else "medium",
                message=message,
                nextAction=next_action,
                relatedMeasurement=measurement_name,
                createdAt=created_at,
            )
        )

    def _torso_recommendation(
        self,
        fit_id: str,
        measurement: MeasurementValue,
        bike_type: str,
        created_at: datetime,
    ) -> Recommendation | None:
        if measurement.status != "informational":
            return None

        label, very_aggressive = self._torso_interpretation(measurement.value, bike_type)
        bike_label = "triathlon/aero" if bike_type == "triathlon_aero" else "road"
        message = (
            f"Your torso angle of {measurement.value} degrees is in the {label} range "
            f"of the starter interpretation for {bike_label} riding."
        )
        if self._is_low_confidence(measurement):
            message = f"{message} {LOW_CONFIDENCE_NOTE}"

        return Recommendation(
            id=f"rec_{fit_id}_torsoAngle",
            fitSessionId=fit_id,
            area="torso_position",
            severity="info",
            message=message,
            nextAction=(
                "Confirm that breathing, comfort, and power feel sustainable."
                if very_aggressive
                else None
            ),
            relatedMeasurement="torsoAngle",
            createdAt=created_at,
        )

    def _torso_interpretation(self, value: float, bike_type: str) -> tuple[str, bool]:
        buckets = TORSO_BUCKETS.get(bike_type, TORSO_BUCKETS["road"])
        for threshold, label in buckets:
            if threshold is None or value >= threshold:
                return label, threshold is None

        return buckets[-1][1], True

    def _summary(
        self,
        measurements: FitMeasurement,
        pose_results: list[PoseResult],
        recommendations: list[Recommendation],
    ) -> ReportSummary:
        values = self._measurement_values(measurements)
        if any(measurement.status == "invalid" for measurement in values) or any(not result.landmarks for result in pose_results):
            return ReportSummary(
                status="failed",
                message="Analysis failed because one or more required landmarks could not be measured reliably.",
            )
        if any(result.warnings for result in pose_results) or any(self._is_low_confidence(measurement) for measurement in values):
            return ReportSummary(
                status="low_confidence",
                message="Analysis completed, but landmark confidence was low in one or more selected frames.",
            )
        if any(measurement.status in {"below_range", "above_range"} for measurement in values):
            return ReportSummary(
                status="needs_adjustment",
                message="One or more measurements are outside the starter target ranges.",
            )
        return ReportSummary(
            status="good",
            message="Key measurements are within the starter target ranges.",
        )

    def _frames(
        self,
        pose_by_type: dict[str, PoseResult],
        frame_by_id: dict[str, ExtractedFrame],
    ) -> FitReportFrames:
        return FitReportFrames(
            bottom=self._frame("bottom", pose_by_type, frame_by_id),
            top=self._frame("top", pose_by_type, frame_by_id),
            stable=self._frame("stable", pose_by_type, frame_by_id),
        )

    def _frame(
        self,
        frame_type: str,
        pose_by_type: dict[str, PoseResult],
        frame_by_id: dict[str, ExtractedFrame],
    ) -> FitReportFrame:
        pose_result = pose_by_type[frame_type]
        frame = frame_by_id[pose_result.frameId]
        return FitReportFrame(
            frameId=frame.id,
            imageUrl=frame.imageUrl,
            overlayImageUrl=pose_result.overlayImageUrl,
        )

    def _report_warnings(self, pose_results: list[PoseResult]) -> list[ReportWarning]:
        warnings = [STARTER_WARNING]
        seen_session_codes: set[str] = set()
        for result in pose_results:
            for warning in result.warnings:
                code, _, detail = warning.partition(":")
                if code == BOTH_SIDES_LOW_CONFIDENCE:
                    # Session-wide warning stamped on every frame; report it once.
                    if code in seen_session_codes:
                        continue
                    seen_session_codes.add(code)

                warnings.append(
                    ReportWarning(
                        code=code,
                        message=self._humanize_warning(code, detail, result.frameType),
                    )
                )
        return warnings

    def _humanize_warning(self, code: str, detail: str, frame_type: str) -> str:
        names = detail.replace(",", ", ")
        if code == "MISSING_LANDMARKS":
            return (
                f"Some landmarks ({names}) could not be detected in the selected "
                f"{frame_type} frame, so related measurements may be invalid."
            )
        if code == "LOW_LANDMARK_CONFIDENCE":
            return (
                f"Landmark confidence was low for {names} in the selected "
                f"{frame_type} frame, so related measurements may be less reliable."
            )
        if code == "POSE_DETECTION_FAILED":
            return f"No rider pose could be detected in the selected {frame_type} frame."
        if code == BOTH_SIDES_LOW_CONFIDENCE:
            return (
                "Both body sides had low landmark confidence, so the analysis may be "
                "less reliable. Record again with a clear side view if possible."
            )
        return f"A recording quality issue ({code}) was detected in the selected {frame_type} frame."

    def _landmark_points(
        self,
        landmarks: list[PoseLandmark],
        frame: ExtractedFrame | None,
    ) -> dict[str, tuple[float, float]]:
        # MediaPipe coordinates are normalized per axis, so angles must be
        # computed in pixel space or non-square frames distort them.
        if frame is None or not frame.width or not frame.height:
            return {landmark.name: (landmark.x, landmark.y) for landmark in landmarks}

        return {
            landmark.name: (landmark.x * frame.width, landmark.y * frame.height)
            for landmark in landmarks
        }

    def _range_status(self, value: float, target_min: float, target_max: float) -> MeasurementStatus:
        if value < target_min:
            return "below_range"
        if value > target_max:
            return "above_range"
        return "within_range"

    def _measurement_confidence(
        self,
        pose_result: PoseResult,
        landmark_names: tuple[str, ...],
    ) -> MeasurementConfidence:
        visibilities = {
            landmark.name: landmark.visibility or 0.0
            for landmark in pose_result.landmarks
        }
        return bucket_confidence(min(visibilities.get(name, 0.0) for name in landmark_names))

    def _is_low_confidence(self, measurement: MeasurementValue) -> bool:
        return measurement.confidence == "low"

    def _is_sane(self, name: str, value: float) -> bool:
        minimum, maximum = SANE_RANGES[name]
        return isfinite(value) and minimum <= value <= maximum

    def _measurement_values(self, measurements: FitMeasurement) -> list[MeasurementValue]:
        return [
            measurements.kneeAngleBottom,
            measurements.hipAngleTop,
            measurements.torsoAngle,
            measurements.shoulderAngle,
            measurements.elbowAngle,
        ]

    def _write_angle_overlays(
        self,
        measurements: FitMeasurement,
        pose_by_type: dict[str, PoseResult],
        frame_by_id: dict[str, ExtractedFrame],
    ) -> None:
        self._write_frame_overlay(
            pose_by_type.get("bottom"),
            frame_by_id,
            [
                ("kneeAngleBottom", measurements.kneeAngleBottom, ("hip", "knee", "ankle")),
            ],
        )
        self._write_frame_overlay(
            pose_by_type.get("top"),
            frame_by_id,
            [
                ("hipAngleTop", measurements.hipAngleTop, ("shoulder", "hip", "knee")),
            ],
        )
        self._write_frame_overlay(
            pose_by_type.get("stable"),
            frame_by_id,
            [
                ("torsoAngle", measurements.torsoAngle, ("horizontal", "hip", "shoulder")),
                ("shoulderAngle", measurements.shoulderAngle, ("hip", "shoulder", "elbow")),
                ("elbowAngle", measurements.elbowAngle, ("shoulder", "elbow", "wrist")),
            ],
        )

    def _write_frame_overlay(
        self,
        pose_result: PoseResult | None,
        frame_by_id: dict[str, ExtractedFrame],
        annotations: list[tuple[str, MeasurementValue, tuple[str, str, str]]],
    ) -> None:
        if pose_result is None or pose_result.overlayImagePath is None:
            return

        frame = frame_by_id.get(pose_result.frameId)
        if frame is None or frame.imagePath is None:
            return

        if self.object_storage is not None:
            self._write_object_storage_overlay(
                pose_result,
                frame,
                annotations,
            )
            return

        image = cv2.imread(str(self.backend_dir / frame.imagePath))
        if image is None:
            return

        self._annotate_overlay(image, pose_result, annotations)
        output_path = self.backend_dir / pose_result.overlayImagePath
        write_image_atomic(output_path, image)

    def _write_object_storage_overlay(
        self,
        pose_result: PoseResult,
        frame: ExtractedFrame,
        annotations: list[tuple[str, MeasurementValue, tuple[str, str, str]]],
    ) -> None:
        with tempfile.TemporaryDirectory(prefix="bike-fit-overlay-") as temp_dir:
            input_path = Path(temp_dir) / "frame.jpg"
            output_path = Path(temp_dir) / "overlay.jpg"
            self.object_storage.download_file(frame.imagePath or "", input_path)
            image = cv2.imread(str(input_path))
            if image is None:
                return

            self._annotate_overlay(image, pose_result, annotations)
            if write_image_atomic(output_path, image):
                self.object_storage.upload_file(
                    output_path,
                    pose_result.overlayImagePath or "",
                    content_type="image/jpeg",
                )

    def _annotate_overlay(
        self,
        image,
        pose_result: PoseResult,
        annotations: list[tuple[str, MeasurementValue, tuple[str, str, str]]],
    ) -> None:
        landmarks = {landmark.name: landmark for landmark in pose_result.landmarks}
        height, width = image.shape[:2]
        points = {
            name: self._pixel_point(landmark, width, height)
            for name, landmark in landmarks.items()
        }

        self._draw_skeleton(image, points)
        for name, measurement, point_names in annotations:
            if measurement.status == "invalid" and measurement.value == 0:
                continue

            self._draw_angle_annotation(image, name, measurement, point_names, points)

    def _draw_skeleton(self, image, points: dict[str, tuple[int, int]]) -> None:
        scale = self._overlay_scale(image)
        line_width = self._scaled(7, scale)
        outer_radius = self._scaled(18, scale)
        inner_radius = self._scaled(13, scale)
        point_width = self._scaled(5, scale)

        for start_name, end_name in SKELETON_CONNECTIONS:
            start = points.get(start_name)
            end = points.get(end_name)
            if start is None or end is None:
                continue

            cv2.line(image, start, end, SKELETON_COLOR, line_width, cv2.LINE_AA)

        for point in points.values():
            cv2.circle(image, point, outer_radius, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(image, point, inner_radius, POINT_COLOR, -1, cv2.LINE_AA)
            cv2.circle(image, point, outer_radius, POINT_COLOR, point_width, cv2.LINE_AA)

    def _draw_angle_annotation(
        self,
        image,
        name: str,
        measurement: MeasurementValue,
        point_names: tuple[str, str, str],
        points: dict[str, tuple[int, int]],
    ) -> None:
        start_name, vertex_name, end_name = point_names
        vertex = points.get(vertex_name)
        end = points.get(end_name)
        if vertex is None or end is None:
            return

        if start_name == "horizontal":
            # Point the horizontal reference toward the shoulder's side so the
            # drawn arc matches the reported acute torso angle for riders facing
            # either direction (torsoAngle folds to the smaller angle), and scale
            # its length with the frame like every other drawn dimension.
            horizontal_length = self._scaled(80, self._overlay_scale(image))
            horizontal_offset = horizontal_length if end[0] >= vertex[0] else -horizontal_length
            start = (vertex[0] + horizontal_offset, vertex[1])
        else:
            start = points.get(start_name)
        if start is None:
            return

        scale = self._overlay_scale(image)
        angle_width = self._scaled(8, scale)
        cv2.line(image, start, vertex, ANGLE_COLOR, angle_width, cv2.LINE_AA)
        cv2.line(image, vertex, end, ANGLE_COLOR, angle_width, cv2.LINE_AA)
        self._draw_arc(image, start, vertex, end)
        label_point = self._label_point(start, vertex, end, image.shape[1], image.shape[0])
        self._draw_label(image, f"{self._short_label(name)} {format(measurement.value, '.1f')}deg", label_point)

    def _draw_arc(
        self,
        image,
        start: tuple[int, int],
        vertex: tuple[int, int],
        end: tuple[int, int],
    ) -> None:
        scale = self._overlay_scale(image)
        radius = self._scaled(92, scale)
        start_angle = self._angle_degrees(vertex, start)
        end_angle = self._angle_degrees(vertex, end)
        delta = (end_angle - start_angle + 360) % 360
        if delta > 180:
            start_angle, end_angle = end_angle, start_angle
        if end_angle < start_angle:
            end_angle += 360

        cv2.ellipse(
            image,
            vertex,
            (radius, radius),
            0,
            start_angle,
            end_angle,
            ANGLE_COLOR,
            self._scaled(7, scale),
            cv2.LINE_AA,
        )

    def _draw_label(self, image, text: str, point: tuple[int, int]) -> None:
        scale = self._overlay_scale(image)
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.42 * scale
        thickness = self._scaled(1, scale)
        padding = self._scaled(5, scale)
        text_size, baseline = cv2.getTextSize(text, font, font_scale, thickness)
        x, y = point
        margin = self._scaled(10, scale)
        x = max(margin, min(x, image.shape[1] - text_size[0] - padding * 2 - margin))
        y = max(text_size[1] + padding * 2 + margin, min(y, image.shape[0] - margin))
        top_left = (x, y - text_size[1] - padding * 2)
        bottom_right = (x + text_size[0] + padding * 2, y + baseline)
        cv2.rectangle(image, top_left, bottom_right, (255, 255, 255), -1)
        cv2.rectangle(image, top_left, bottom_right, ANGLE_COLOR, self._scaled(1, scale))
        cv2.putText(
            image,
            text,
            (x + padding, y - padding),
            font,
            font_scale,
            TEXT_COLOR,
            thickness,
            cv2.LINE_AA,
        )

    def _label_point(
        self,
        start: tuple[int, int],
        vertex: tuple[int, int],
        end: tuple[int, int],
        width: int,
        height: int,
    ) -> tuple[int, int]:
        start_vector = self._unit_vector(vertex, start)
        end_vector = self._unit_vector(vertex, end)
        label_vector = (start_vector[0] + end_vector[0], start_vector[1] + end_vector[1])
        if label_vector == (0.0, 0.0):
            label_vector = (0.0, -1.0)

        length = max((label_vector[0] ** 2 + label_vector[1] ** 2) ** 0.5, 1.0)
        offset = self._scaled(150, max(width, height) / BASE_OVERLAY_SIZE)
        x = int(vertex[0] + (label_vector[0] / length) * offset)
        y = int(vertex[1] + (label_vector[1] / length) * offset)
        return max(0, min(x, width - 1)), max(0, min(y, height - 1))

    def _pixel_point(self, landmark: PoseLandmark, width: int, height: int) -> tuple[int, int]:
        x = min(max(landmark.x, 0.0), 1.0)
        y = min(max(landmark.y, 0.0), 1.0)
        return int(x * width), int(y * height)

    def _angle_degrees(self, vertex: tuple[int, int], point: tuple[int, int]) -> float:
        return (atan2(point[1] - vertex[1], point[0] - vertex[0]) * 180 / 3.141592653589793) % 360

    def _unit_vector(self, start: tuple[int, int], end: tuple[int, int]) -> tuple[float, float]:
        x = end[0] - start[0]
        y = end[1] - start[1]
        length = max((x**2 + y**2) ** 0.5, 1.0)
        return x / length, y / length

    def _overlay_scale(self, image) -> float:
        height, width = image.shape[:2]
        return max(max(width, height) / BASE_OVERLAY_SIZE, 1.0)

    def _scaled(self, value: int, scale: float) -> int:
        return max(1, int(round(value * scale)))

    def _short_label(self, name: str) -> str:
        return {
            "kneeAngleBottom": "knee",
            "hipAngleTop": "hip",
            "torsoAngle": "torso",
            "shoulderAngle": "shoulder",
            "elbowAngle": "elbow",
        }[name]
