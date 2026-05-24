from datetime import UTC, datetime
from math import isfinite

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


class ReportService:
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
            ),
            hipAngleTop=self._angle_measurement(
                name="hipAngleTop",
                frame_type="top",
                pose_result=pose_by_type.get("top"),
                target_range=(45, 65) if fit_session.bikeType == "triathlon_aero" else (50, 70),
                calculator=angle_service.hipAngleTop,
            ),
            torsoAngle=self._torso_measurement(pose_by_type.get("stable"), fit_session.bikeType),
            shoulderAngle=self._angle_measurement(
                name="shoulderAngle",
                frame_type="stable",
                pose_result=pose_by_type.get("stable"),
                target_range=(75, 105),
                calculator=angle_service.shoulderAngle,
            ),
            elbowAngle=self._angle_measurement(
                name="elbowAngle",
                frame_type="stable",
                pose_result=pose_by_type.get("stable"),
                target_range=(80, 110),
                calculator=angle_service.elbowAngle,
            ),
            createdAt=now,
        )
        recommendations = self._recommendations(fit_session.id, measurements, now)
        summary = self._summary(measurements, pose_results, recommendations)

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
    ) -> MeasurementValue:
        target_min, target_max = target_range
        if pose_result is None:
            return self._invalid_measurement(None, target_range)

        landmarks = self._landmark_points(pose_result.landmarks)
        try:
            value = round(calculator(landmarks), 1)
        except (KeyError, InvalidAngleError):
            return self._invalid_measurement(pose_result.frameId, target_range)

        if not self._is_sane(name, value):
            return MeasurementValue(
                value=value,
                unit="degrees",
                frameId=pose_result.frameId,
                status="invalid",
                targetRange=TargetRange(min=target_min, max=target_max),
                targetMin=target_min,
                targetMax=target_max,
                confidence=self._confidence(pose_result),
            )

        return MeasurementValue(
            value=value,
            unit="degrees",
            frameId=pose_result.frameId,
            status=self._range_status(value, target_min, target_max),
            targetRange=TargetRange(min=target_min, max=target_max),
            targetMin=target_min,
            targetMax=target_max,
            confidence=self._confidence(pose_result),
        )

    def _torso_measurement(self, pose_result: PoseResult | None, bike_type: str) -> MeasurementValue:
        if pose_result is None:
            return self._invalid_measurement(None, None)

        landmarks = self._landmark_points(pose_result.landmarks)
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
            confidence=self._confidence(pose_result),
        )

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
        if self._torso_is_very_aggressive(measurements.torsoAngle):
            recommendations.append(
                Recommendation(
                    id=f"rec_{fit_id}_torsoAngle",
                    fitSessionId=fit_id,
                    area="torso_position",
                    severity="info",
                    message="Your torso angle is very aggressive by the starter interpretation.",
                    nextAction="Confirm that breathing, comfort, and power feel sustainable.",
                    relatedMeasurement="torsoAngle",
                    createdAt=created_at,
                )
            )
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
        recommendations.append(
            Recommendation(
                id=f"rec_{fit_id}_{measurement_name}",
                fitSessionId=fit_id,
                area=area,
                severity="medium",
                message=message,
                nextAction=next_action,
                relatedMeasurement=measurement_name,
                createdAt=created_at,
            )
        )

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
        for result in pose_results:
            for warning in result.warnings:
                warnings.append(
                    ReportWarning(
                        code=warning.split(":", 1)[0],
                        message=f"{warning} in the selected {result.frameType} frame.",
                    )
                )
        return warnings

    def _landmark_points(self, landmarks: list[PoseLandmark]) -> dict[str, tuple[float, float]]:
        return {landmark.name: (landmark.x, landmark.y) for landmark in landmarks}

    def _range_status(self, value: float, target_min: float, target_max: float) -> MeasurementStatus:
        if value < target_min:
            return "below_range"
        if value > target_max:
            return "above_range"
        return "within_range"

    def _confidence(self, pose_result: PoseResult) -> MeasurementConfidence:
        if pose_result.averageConfidence >= CONFIDENCE_HIGH:
            return "high"
        if pose_result.averageConfidence >= CONFIDENCE_MEDIUM:
            return "medium"
        return "low"

    def _is_low_confidence(self, measurement: MeasurementValue) -> bool:
        return measurement.confidence == "low"

    def _is_sane(self, name: str, value: float) -> bool:
        minimum, maximum = SANE_RANGES[name]
        return isfinite(value) and minimum <= value <= maximum

    def _torso_is_very_aggressive(self, measurement: MeasurementValue) -> bool:
        return measurement.status == "informational" and measurement.value < 15

    def _measurement_values(self, measurements: FitMeasurement) -> list[MeasurementValue]:
        return [
            measurements.kneeAngleBottom,
            measurements.hipAngleTop,
            measurements.torsoAngle,
            measurements.shoulderAngle,
            measurements.elbowAngle,
        ]
