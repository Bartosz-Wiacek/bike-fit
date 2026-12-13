import pytest

from app.services.report_service import ReportService
from tests.factories import (
    BOTTOM_FRAME_ID,
    STABLE_FRAME_ID,
    TOP_FRAME_ID,
    make_fit_session,
    make_frames,
    make_pose_results,
)

# Normalized coordinates chosen as exact 1920ths so the pixel-space angles are
# exact: 0.78125 = 1500/1920, 0.53125 = 1020/1920, 0.8125 = 1560/1920.
PIXEL_BOTTOM = {
    "shoulder": (0.30, 0.10),
    "elbow": (0.35, 0.20),
    "wrist": (0.40, 0.30),
    "hip": (0.5, 0.0),
    "knee": (0.5, 0.5),
    "ankle": (0.78125, 1.0),
}
PIXEL_TOP = {
    "shoulder": (0.5, 0.0),
    "elbow": (0.60, 0.10),
    "wrist": (0.70, 0.20),
    "hip": (0.5, 0.5),
    "knee": (0.78125, 0.0),
    "ankle": (0.60, 0.90),
}
PIXEL_STABLE = {
    "shoulder": (0.53125, 0.25),
    "elbow": (0.53125, 0.75),
    "wrist": (0.8125, 0.25),
    "hip": (0.25, 0.75),
    "knee": (0.30, 0.85),
    "ankle": (0.32, 0.95),
}


def build_report(pose_results, dims):
    return ReportService().build_report(
        fit_session=make_fit_session(),
        frames=make_frames(dims=dims),
        pose_results=pose_results,
    )


def test_knee_angle_uses_pixel_space_on_16_9_frame():
    report = build_report(
        make_pose_results(bottom=PIXEL_BOTTOM),
        dims={BOTTOM_FRAME_ID: (1920, 1080)},
    )

    measurement = report.measurements.kneeAngleBottom
    assert measurement.value == pytest.approx(135.0)
    assert measurement.status == "below_range"


def test_stable_frame_angles_use_pixel_space():
    report = build_report(
        make_pose_results(stable=PIXEL_STABLE),
        dims={STABLE_FRAME_ID: (1920, 1080)},
    )

    assert report.measurements.torsoAngle.value == pytest.approx(45.0)
    assert report.measurements.torsoAngle.status == "informational"
    assert report.measurements.shoulderAngle.value == pytest.approx(45.0)
    assert report.measurements.shoulderAngle.status == "below_range"
    assert report.measurements.elbowAngle.value == pytest.approx(45.0)
    assert report.measurements.elbowAngle.status == "below_range"


def test_hip_angle_top_uses_pixel_space():
    report = build_report(
        make_pose_results(top=PIXEL_TOP),
        dims={TOP_FRAME_ID: (1920, 1080)},
    )

    measurement = report.measurements.hipAngleTop
    assert measurement.value == pytest.approx(45.0)
    assert measurement.status == "below_range"


@pytest.mark.parametrize("dims", [(None, None), (1920, None), (0, 1080), (-1, 1080)])
def test_missing_dimensions_never_use_distorted_coordinates(dims):
    report = build_report(make_pose_results(bottom=PIXEL_BOTTOM), {BOTTOM_FRAME_ID: dims})
    assert report.measurements.kneeAngleBottom.status == "invalid"
    assert not any(item.area == "saddle_height" for item in report.recommendations)
