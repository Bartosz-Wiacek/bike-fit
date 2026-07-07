import pytest

from app.services.report_service import ReportService
from tests.factories import (
    BOTTOM_FRAME_ID,
    bottom_landmarks,
    make_fit_session,
    make_frames,
    make_pose_result,
    make_pose_results,
    stable_landmarks,
    top_landmarks,
)


def build_report(pose_results, bike_type="road", frames=None):
    return ReportService().build_report(
        fit_session=make_fit_session(bike_type),
        frames=frames or make_frames(),
        pose_results=pose_results,
    )


def test_report_status_good_when_all_measurements_within_range():
    report = build_report(make_pose_results())

    assert report.summary is not None
    assert report.summary.status == "good"
    assert report.measurements.kneeAngleBottom.status == "within_range"
    assert report.measurements.hipAngleTop.status == "within_range"
    assert report.measurements.torsoAngle.status == "informational"
    assert report.measurements.shoulderAngle.status == "within_range"
    assert report.measurements.elbowAngle.status == "within_range"
    assert not any(recommendation.severity == "medium" for recommendation in report.recommendations)
    assert not any(recommendation.area == "recording_quality" for recommendation in report.recommendations)


def test_report_generates_knee_recommendation_below_range():
    report = build_report(make_pose_results(bottom=bottom_landmarks(134)))

    assert report.summary is not None
    assert report.summary.status == "needs_adjustment"
    assert report.measurements.kneeAngleBottom.value == pytest.approx(134.0)
    assert report.measurements.kneeAngleBottom.status == "below_range"
    assert any(
        recommendation.area == "saddle_height"
        and recommendation.severity == "medium"
        and recommendation.relatedMeasurement == "kneeAngleBottom"
        and "raising the saddle" in (recommendation.nextAction or "")
        and "3 to 5 mm" in (recommendation.nextAction or "")
        for recommendation in report.recommendations
    )


def test_report_generates_knee_recommendation_above_range():
    report = build_report(make_pose_results(bottom=bottom_landmarks(155)))

    assert report.measurements.kneeAngleBottom.status == "above_range"
    assert any(
        recommendation.area == "saddle_height"
        and "lowering the saddle" in (recommendation.nextAction or "")
        and "3 to 5 mm" in (recommendation.nextAction or "")
        for recommendation in report.recommendations
    )


def test_report_status_low_confidence_for_low_pose_confidence():
    pose_results = [
        make_pose_result(
            "bottom",
            BOTTOM_FRAME_ID,
            bottom_landmarks(),
            confidence=0.55,
            valid=False,
            warnings=["LOW_LANDMARK_CONFIDENCE:knee"],
        ),
        *make_pose_results()[1:],
    ]
    report = build_report(pose_results)

    assert report.summary is not None
    assert report.summary.status == "low_confidence"
    assert report.measurements.kneeAngleBottom.confidence == "low"


def test_report_status_low_confidence_from_measurement_confidence_alone():
    report = build_report(make_pose_results(bottom_visibility={"ankle": 0.5}))

    assert report.summary is not None
    assert report.summary.status == "low_confidence"
    assert any(
        recommendation.area == "recording_quality" for recommendation in report.recommendations
    )


def test_report_status_failed_when_pose_detection_returned_no_landmarks():
    pose_results = [
        make_pose_result(
            "bottom",
            BOTTOM_FRAME_ID,
            {},
            valid=False,
            warnings=["POSE_DETECTION_FAILED"],
            selected_side=None,
        ),
        *make_pose_results()[1:],
    ]
    report = build_report(pose_results)

    assert report.summary is not None
    assert report.summary.status == "failed"
    assert report.status == "failed"


def test_missing_landmark_marks_measurement_invalid_and_report_failed():
    incomplete = {name: point for name, point in bottom_landmarks().items() if name != "ankle"}
    report = build_report(make_pose_results(bottom=incomplete))

    assert report.measurements.kneeAngleBottom.status == "invalid"
    assert report.measurements.kneeAngleBottom.confidence == "low"
    assert report.summary is not None
    assert report.summary.status == "failed"


def test_insane_angle_marks_measurement_invalid_and_report_failed():
    report = build_report(make_pose_results(bottom=bottom_landmarks(45)))

    assert report.measurements.kneeAngleBottom.value == pytest.approx(45.0)
    assert report.measurements.kneeAngleBottom.status == "invalid"
    assert report.summary is not None
    assert report.summary.status == "failed"
    assert not any(
        recommendation.area == "saddle_height" for recommendation in report.recommendations
    )


def test_hip_below_range_recommends_hip_closure_review():
    report = build_report(make_pose_results(top=top_landmarks(47)))

    assert report.measurements.hipAngleTop.status == "below_range"
    assert any(
        recommendation.area == "hip_closure"
        and recommendation.relatedMeasurement == "hipAngleTop"
        for recommendation in report.recommendations
    )


@pytest.mark.parametrize(
    ("hip_angle", "bike_type", "expected_status", "expected_range"),
    [
        (47, "road", "below_range", (50, 70)),
        (47, "triathlon_aero", "within_range", (45, 65)),
        (68, "road", "within_range", (50, 70)),
        (68, "triathlon_aero", "above_range", (45, 65)),
    ],
)
def test_hip_target_range_depends_on_bike_type(hip_angle, bike_type, expected_status, expected_range):
    report = build_report(make_pose_results(top=top_landmarks(hip_angle)), bike_type=bike_type)

    measurement = report.measurements.hipAngleTop
    assert measurement.status == expected_status
    assert measurement.targetRange is not None
    assert (measurement.targetRange.min, measurement.targetRange.max) == expected_range


def test_torso_very_aggressive_threshold_is_bike_type_specific():
    road_report = build_report(make_pose_results(stable=stable_landmarks(12)), bike_type="road")
    aero_report = build_report(
        make_pose_results(stable=stable_landmarks(12)), bike_type="triathlon_aero"
    )
    very_aero_report = build_report(
        make_pose_results(stable=stable_landmarks(6)), bike_type="triathlon_aero"
    )

    road_torso = _torso_recommendation(road_report)
    assert "the very aggressive range" in road_torso.message
    assert road_torso.nextAction is not None
    assert "breathing" in road_torso.nextAction

    aero_torso = _torso_recommendation(aero_report)
    assert "the aggressive aero range" in aero_torso.message
    assert aero_torso.nextAction is None

    very_aero_torso = _torso_recommendation(very_aero_report)
    assert "the very aggressive aero range" in very_aero_torso.message
    assert very_aero_torso.nextAction is not None


@pytest.mark.parametrize(
    ("bike_type", "torso_angle", "expected_label"),
    [
        ("road", 45, "the upright range"),
        ("road", 30, "the moderate range"),
        ("road", 20, "the aggressive range"),
        ("road", 15, "the aggressive range"),
        ("road", 12, "the very aggressive range"),
        ("triathlon_aero", 30, "the upright for aero range"),
        ("triathlon_aero", 20, "the moderate aero range"),
        ("triathlon_aero", 12, "the aggressive aero range"),
        ("triathlon_aero", 8, "the aggressive aero range"),
        ("triathlon_aero", 6, "the very aggressive aero range"),
    ],
)
def test_torso_interpretation_recommendation_states_bucket(bike_type, torso_angle, expected_label):
    report = build_report(
        make_pose_results(stable=stable_landmarks(torso_angle)), bike_type=bike_type
    )

    torso_recommendations = [
        recommendation
        for recommendation in report.recommendations
        if recommendation.area == "torso_position"
    ]
    assert len(torso_recommendations) == 1
    assert torso_recommendations[0].severity == "info"
    assert expected_label in torso_recommendations[0].message


def test_report_carries_selected_side():
    report = build_report(make_pose_results())

    assert report.selectedSide == "left"


def _torso_recommendation(report):
    return next(
        recommendation
        for recommendation in report.recommendations
        if recommendation.area == "torso_position"
    )
