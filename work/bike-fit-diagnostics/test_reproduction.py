"""Stage-02 checks. Synthetic points do NOT verify MediaPipe detection quality.

Strict xfails execute full assertions; --runxfail exposes the unfixed failures.
Existing backend tests are intentionally untouched.
"""
import math

import pytest

from reproduction_cases import (
    fits, frames, geometry_report, poses, report, seed, StorageService,
    SaveSelectedFramesRequest, VideoAsset,
)
from app.api.errors import APIErrorException
from app.services import angle_service
from app.services.angle_service import InvalidAngleError
from app.services.frame_service import FrameService


def defect(identifier, explanation):
    return pytest.mark.xfail(strict=True, reason=f"Stage 02 {identifier}: {explanation}")


@pytest.mark.parametrize("a,b,c,expected", [
    ((0, 0), (1, 0), (2, 0), 180),
    ((1, 0), (0, 0), (0, 1), 90),
    ((1, 0), (0, 0), (1, 1), 45),
])
def test_known_interior_angles(a, b, c, expected):
    assert angle_service.calculate_angle(a, b, c) == pytest.approx(expected)


def test_duplicate_vertex_is_rejected():
    with pytest.raises(InvalidAngleError):
        angle_service.calculate_angle((0, 0), (0, 0), (1, 1))


@pytest.mark.parametrize("mirror,rotate,width,height", [
    (False, False, 1920, 1080), (True, False, 1920, 1080),
    (False, True, 1080, 1920), (True, True, 1080, 1920),
])
def test_pixel_geometry_mirror_and_rotation(mirror, rotate, width, height):
    # Vectors (0,-540), (540,540): acos(-1/sqrt(2)) = 135°.
    result = geometry_report(width, height, mirror, rotate)
    assert result.measurements.kneeAngleBottom.value == pytest.approx(135)
    assert result.measurements.kneeAngleBottom.status == "below_range"


@pytest.mark.parametrize("dx,dy", [(1, -1), (-1, -1), (1, 1), (-1, 1)])
def test_torso_is_acute_angle_to_image_horizontal(dx, dy):
    assert angle_service.torsoAngle({"hip": (0, 0), "shoulder": (dx, dy)}) == pytest.approx(45)


@defect("D01", "unknown image metric must not produce a usable fitting measurement")
@pytest.mark.parametrize("width,height", [(None, None), (1920, None), (0, 1080), (-1920, 1080)])
def test_missing_or_invalid_dimensions_do_not_silently_change_metric(width, height):
    # No JPEG is available to recover dimensions, so invalid is the only justified result.
    result = geometry_report(width, height)
    assert result.measurements.kneeAngleBottom.status == "invalid"


@defect("D14-N", "nonfinite coordinates must raise a handled invalid-angle error")
@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_nonfinite_coordinates_rejected(bad):
    with pytest.raises(InvalidAngleError):
        angle_service.calculate_angle((bad, 0), (0, 0), (1, 1))


def test_nonfinite_torso_cannot_look_informational():
    points = poses()
    for p in points[2].landmarks:
        if p.name == "shoulder":
            p.x = math.nan
    assert report(points).measurements.torsoAngle.status == "invalid"


@pytest.mark.parametrize("width,height", [(1000, 1000), (1600, 900), (900, 1600), (1200, 900)])
def test_aspect_ratio_uses_independent_axis_scale(width, height):
    points = poses()
    for p in points[0].landmarks:
        if p.name in {"hip", "knee", "ankle"}:
            p.x, p.y = {"hip": (0.5, 0.1), "knee": (0.5, 0.5), "ankle": (0.75, 0.9)}[p.name]
    images = frames()
    images[0] = images[0].model_copy(update={"width": width, "height": height})
    expected = round(180 - math.degrees(math.atan2(0.25 * width, 0.4 * height)), 1)
    assert report(points, images).measurements.kneeAngleBottom.value == pytest.approx(expected)


@defect("D14-B", "required landmarks outside the image must be invalid, not high-confidence advice")
def test_out_of_image_required_points_are_invalid():
    points = poses()
    for p in points[0].landmarks:
        p.x += 2
        p.y += 2
    assert report(points).measurements.kneeAngleBottom.status == "invalid"


@defect("D08", "unreliable knee geometry must not prescribe a bicycle correction")
def test_low_confidence_requires_recording_review_instead_of_saddle_adjustment():
    result = report(poses(knee=134, ankle_visibility=0.1))
    assert result.measurements.kneeAngleBottom.confidence == "low"
    assert result.summary.status == "low_confidence"
    actions = [r.nextAction.lower() for r in result.recommendations if r.relatedMeasurement == "kneeAngleBottom"]
    assert actions, "Provide an actionable recording/reselection instruction"
    assert all("raise" not in action and "lower" not in action and "3 to 5" not in action for action in actions)
    assert all(any(word in action for word in ("record", "review", "select")) for action in actions)


@pytest.mark.parametrize("value,status,action", [(134, "below_range", "rais"), (145, "within_range", None), (156, "above_range", "lower")])
def test_high_confidence_knee_rules_match_specification(value, status, action):
    result = report(poses(knee=value))
    assert result.measurements.kneeAngleBottom.status == status
    recommendations = [r for r in result.recommendations if r.area == "saddle_height"]
    if action:
        assert any(action in r.nextAction.lower() for r in recommendations)
    else:
        assert all(r.severity == "info" for r in recommendations)


def test_context_matches_documented_rules_without_validating_biomechanics():
    road, aero = report(poses(hip=47)), report(poses(hip=47), bike="triathlon_aero")
    assert road.measurements.hipAngleTop.status == "below_range"
    assert aero.measurements.hipAngleTop.status == "within_range"
    results = [report(goal=goal) for goal in ("comfort", "balanced", "performance")]
    assert [r.measurements.kneeAngleBottom.value for r in results] == [145] * 3
    assert len({tuple((r.area, r.severity, r.nextAction) for r in result.recommendations) for result in results}) == 1


def test_missing_ankle_is_invalid_and_saddle_advice_is_suppressed():
    points = poses()
    points[0].landmarks = [p for p in points[0].landmarks if p.name != "ankle"]
    result = report(points)
    assert result.measurements.kneeAngleBottom.status == "invalid"
    assert result.summary.status == "failed"
    assert not any(r.area == "saddle_height" for r in result.recommendations)


@pytest.fixture
def store(tmp_path, monkeypatch):
    storage = StorageService(data_dir=tmp_path)
    monkeypatch.setattr(fits, "storage_service", storage)
    return storage


@defect("D11", "old selection's report must not be served as the current report")
def test_reselection_invalidates_report(store):
    fit, _, _, _ = seed(store)
    fits.save_selected_frames(fit.id, SaveSelectedFramesRequest(
        bottomFrameId="frame_002", topFrameId="frame_001", stableFrameId="frame_003"))
    with pytest.raises(APIErrorException) as error:
        fits.get_fit_report(fit.id)
    assert error.value.code == "REPORT_NOT_FOUND"


@defect("D12", "replacement video with same frame IDs must invalidate cached landmarks")
def test_replaced_video_invalidates_pose_cache(store):
    fit, images, points, _ = seed(store)
    fit = store.attach_video(fit, VideoAsset(id="replacement", storagePath="different"))
    fit = store.attach_extracted_frames(fit, images)
    assert not fits._pose_results_match_selection(fit, store.get_pose_results(fit.id))


@defect("D13", "an invalid sentinel is not a comparable angle")
def test_invalid_measurement_excluded_from_degree_differences(store):
    invalid, _, _, before = seed(store, missing=True)
    valid, _, _, after = seed(store)
    assert before.measurements.kneeAngleBottom.status == "invalid"
    assert after.measurements.kneeAngleBottom.value == 145
    differences = fits._measurement_differences(before.measurements, after.measurements)
    assert "kneeAngleBottom" not in differences


def test_sampling_alias_is_specification_limit_not_detector_error():
    indices = FrameService()._candidate_frame_indices(751, 24)
    assert indices == list(range(30, 721, 30))
    assert {(index / 30) % 1 for index in indices} == {0}
