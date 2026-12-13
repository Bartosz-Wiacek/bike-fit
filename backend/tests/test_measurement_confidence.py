import pytest

from app.services.report_service import ReportService, bucket_confidence
from app.services.side_selection import BOTH_SIDES_LOW_CONFIDENCE
from tests.factories import (
    BOTTOM_FRAME_ID,
    bottom_landmarks,
    make_fit_session,
    make_frames,
    make_pose_result,
    make_pose_results,
)


def build_report(pose_results):
    return ReportService().build_report(
        fit_session=make_fit_session(),
        frames=make_frames(),
        pose_results=pose_results,
    )


@pytest.mark.parametrize(
    ("min_visibility", "expected"),
    [
        (0.95, "high"),
        (0.8, "high"),
        (0.79, "medium"),
        (0.6, "medium"),
        (0.59, "low"),
        (0.0, "low"),
    ],
)
def test_bucket_confidence_boundaries(min_visibility, expected):
    assert bucket_confidence(min_visibility) == expected


def test_low_ankle_visibility_lowers_knee_but_not_other_measurements():
    report = build_report(make_pose_results(bottom_visibility={"ankle": 0.4}))

    assert report.measurements.kneeAngleBottom.confidence == "low"
    assert report.measurements.hipAngleTop.confidence == "high"
    assert report.measurements.elbowAngle.confidence == "high"
    assert report.summary is not None
    assert report.summary.status == "low_confidence"


def test_low_wrist_visibility_isolates_within_stable_frame():
    report = build_report(make_pose_results(stable_visibility={"wrist": 0.5}))

    assert report.measurements.elbowAngle.confidence == "low"
    assert report.measurements.torsoAngle.confidence == "high"
    assert report.measurements.shoulderAngle.confidence == "high"


def test_measurement_confidence_uses_min_not_average():
    report = build_report(
        make_pose_results(bottom_visibility={"hip": 0.95, "knee": 0.95, "ankle": 0.61})
    )

    assert report.measurements.kneeAngleBottom.confidence == "medium"


def test_measurement_confidence_ignores_unused_landmarks():
    report = build_report(
        make_pose_results(bottom_visibility={"shoulder": 0.1, "elbow": 0.1, "wrist": 0.1})
    )

    assert report.measurements.kneeAngleBottom.confidence == "high"


def test_low_confidence_out_of_range_measurement_only_requests_recording():
    report = build_report(
        make_pose_results(bottom=bottom_landmarks(134), bottom_visibility={"ankle": 0.5})
    )

    saddle_recommendations = [
        recommendation
        for recommendation in report.recommendations
        if recommendation.area == "saddle_height"
    ]
    assert not saddle_recommendations
    assert {item.area for item in report.recommendations} == {"recording_quality"}


def test_high_confidence_out_of_range_measurement_keeps_medium_recommendation():
    report = build_report(make_pose_results(bottom=bottom_landmarks(134)))

    saddle_recommendations = [
        recommendation
        for recommendation in report.recommendations
        if recommendation.area == "saddle_height"
    ]
    assert len(saddle_recommendations) == 1
    assert saddle_recommendations[0].severity == "medium"
    assert "raising" in saddle_recommendations[0].nextAction


def test_report_warnings_preserve_machine_codes_with_human_messages():
    pose_results = [
        make_pose_result(
            "bottom",
            BOTTOM_FRAME_ID,
            bottom_landmarks(),
            warnings=["LOW_LANDMARK_CONFIDENCE:knee"],
            valid=False,
        ),
        *make_pose_results()[1:],
    ]
    report = build_report(pose_results)

    warning = next(w for w in report.warnings if w.code == "LOW_LANDMARK_CONFIDENCE")
    assert "LOW_LANDMARK_CONFIDENCE" not in warning.message
    assert "knee" in warning.message
    assert "bottom" in warning.message


def test_missing_landmark_warning_is_humanized():
    pose_results = [
        make_pose_result(
            "bottom",
            BOTTOM_FRAME_ID,
            bottom_landmarks(),
            warnings=["MISSING_LANDMARKS:ankle,wrist"],
            valid=False,
        ),
        *make_pose_results()[1:],
    ]
    report = build_report(pose_results)

    warning = next(w for w in report.warnings if w.code == "MISSING_LANDMARKS")
    assert "MISSING_LANDMARKS:" not in warning.message
    assert "ankle" in warning.message
    assert "wrist" in warning.message


def test_starter_ranges_warning_always_present():
    report = build_report(make_pose_results())

    assert any(warning.code == "STARTER_RANGES" for warning in report.warnings)


def test_both_sides_low_warning_is_deduplicated_and_humanized():
    pose_results = make_pose_results()
    pose_results = [
        result.model_copy(update={"warnings": [BOTH_SIDES_LOW_CONFIDENCE], "valid": False})
        for result in pose_results
    ]
    report = build_report(pose_results)

    side_warnings = [
        warning for warning in report.warnings if warning.code == BOTH_SIDES_LOW_CONFIDENCE
    ]
    assert len(side_warnings) == 1
    assert "Both body sides" in side_warnings[0].message
    assert report.summary is not None
    assert report.summary.status == "low_confidence"


def test_low_presence_blocks_adjustments_despite_high_visibility():
    poses = make_pose_results(bottom=bottom_landmarks(134))
    next(p for p in poses[0].landmarks if p.name == "ankle").presence = 0.1
    report = build_report(poses)
    assert report.measurements.kneeAngleBottom.confidence == "low"
    assert {item.area for item in report.recommendations} == {"recording_quality"}


def test_out_of_frame_point_invalidates_affected_angle():
    poses = make_pose_results()
    next(p for p in poses[0].landmarks if p.name == "ankle").x = 1.01
    assert build_report(poses).measurements.kneeAngleBottom.status == "invalid"
