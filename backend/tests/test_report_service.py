from datetime import UTC, datetime

from app.schemas import ExtractedFrame, FitSession, PoseLandmark, PoseResult
from app.services.report_service import ReportService


def test_report_generates_knee_recommendation_below_range():
    report = ReportService().build_report(
        fit_session=_fit_session(),
        frames=_frames(),
        pose_results=[
            _pose_result("bottom", "frame_001", _bottom_landmarks()),
            _pose_result("top", "frame_002", _top_landmarks()),
            _pose_result("stable", "frame_003", _stable_landmarks()),
        ],
    )

    assert report.summary is not None
    assert report.summary.status == "needs_adjustment"
    assert report.measurements.kneeAngleBottom.status == "below_range"
    assert any(
        recommendation.area == "saddle_height"
        and recommendation.relatedMeasurement == "kneeAngleBottom"
        and "raising the saddle" in (recommendation.nextAction or "")
        for recommendation in report.recommendations
    )


def test_report_status_low_confidence_for_low_pose_confidence():
    report = ReportService().build_report(
        fit_session=_fit_session(),
        frames=_frames(),
        pose_results=[
            _pose_result(
                "bottom",
                "frame_001",
                _bottom_landmarks(),
                confidence=0.55,
                valid=False,
                warnings=["LOW_LANDMARK_CONFIDENCE:knee"],
            ),
            _pose_result("top", "frame_002", _top_landmarks()),
            _pose_result("stable", "frame_003", _stable_landmarks()),
        ],
    )

    assert report.summary is not None
    assert report.summary.status == "low_confidence"
    assert report.measurements.kneeAngleBottom.confidence == "low"


def _fit_session() -> FitSession:
    now = datetime.now(UTC)
    return FitSession(
        id="fit_test",
        bikeType="road",
        goal="balanced",
        status="frames_selected",
        createdAt=now,
        updatedAt=now,
    )


def _frames() -> list[ExtractedFrame]:
    now = datetime.now(UTC)
    return [
        ExtractedFrame(
            id=f"frame_{index:03d}",
            timestampSeconds=float(index),
            imagePath=f"uploads/fit_test/frames/frame_{index:03d}.jpg",
            imageUrl=f"/static/fits/fit_test/frames/frame_{index:03d}.jpg",
            createdAt=now,
        )
        for index in range(1, 4)
    ]


def _pose_result(
    frame_type: str,
    frame_id: str,
    landmarks: dict[str, tuple[float, float]],
    confidence: float = 0.95,
    valid: bool = True,
    warnings: list[str] | None = None,
) -> PoseResult:
    now = datetime.now(UTC)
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
                visibility=confidence,
                presence=confidence,
            )
            for name, point in landmarks.items()
        ],
        averageConfidence=confidence,
        valid=valid,
        warnings=warnings or [],
        overlayImageUrl=f"/static/fits/fit_test/overlays/{frame_id}.jpg",
        createdAt=now,
    )


def _bottom_landmarks() -> dict[str, tuple[float, float]]:
    return {
        "shoulder": (0.20, 0.20),
        "elbow": (0.35, 0.30),
        "wrist": (0.50, 0.40),
        "hip": (0.00, 0.00),
        "knee": (1.00, 0.00),
        "ankle": (1.50, 1.00),
    }


def _top_landmarks() -> dict[str, tuple[float, float]]:
    return {
        "shoulder": (1.00, 0.00),
        "elbow": (1.30, 0.20),
        "wrist": (1.60, 0.30),
        "hip": (0.00, 0.00),
        "knee": (0.50, 0.80),
        "ankle": (0.70, 1.20),
    }


def _stable_landmarks() -> dict[str, tuple[float, float]]:
    return {
        "shoulder": (1.00, 0.00),
        "elbow": (1.00, 1.00),
        "wrist": (2.00, 1.00),
        "hip": (0.00, 0.00),
        "knee": (0.30, 0.90),
        "ankle": (0.50, 1.50),
    }
