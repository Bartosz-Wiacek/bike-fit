import pytest

from app.services.angle_service import (
    InvalidAngleError,
    calculate_angle,
    calculate_fit_angles,
    elbowAngle,
    hipAngleTop,
    kneeAngleBottom,
    shoulderAngle,
    torsoAngle,
)


def test_calculate_angle_straight_line_returns_180_degrees():
    assert calculate_angle((0, 0), (1, 0), (2, 0)) == pytest.approx(180)


def test_calculate_angle_right_angle_returns_90_degrees():
    assert calculate_angle((1, 0), (0, 0), (0, 1)) == pytest.approx(90)


def test_calculate_angle_acute_angle_returns_45_degrees():
    assert calculate_angle((1, 0), (0, 0), (1, 1)) == pytest.approx(45)


def test_calculate_angle_duplicate_vertex_point_raises_invalid_angle_error():
    with pytest.raises(InvalidAngleError):
        calculate_angle((0, 0), (0, 0), (1, 0))


def test_torso_angle_uses_smaller_angle_to_horizontal_for_either_riding_direction():
    assert torsoAngle({"hip": (0, 0), "shoulder": (1, 0)}) == pytest.approx(0)
    assert torsoAngle({"hip": (1, 0), "shoulder": (0, 0)}) == pytest.approx(0)
    assert torsoAngle({"hip": (1, 0), "shoulder": (0, 1)}) == pytest.approx(45)


def test_documented_measurement_helpers_use_expected_landmark_points():
    bottom_landmarks = {
        "hip": (0, 0),
        "knee": (1, 0),
        "ankle": (2, 0),
    }
    top_landmarks = {
        "shoulder": (1, 0),
        "hip": (0, 0),
        "knee": (0, 1),
    }
    stable_landmarks = {
        "hip": (0, 0),
        "shoulder": (1, 0),
        "elbow": (1, 1),
        "wrist": (2, 1),
    }

    assert kneeAngleBottom(bottom_landmarks) == pytest.approx(180)
    assert hipAngleTop(top_landmarks) == pytest.approx(90)
    assert torsoAngle(stable_landmarks) == pytest.approx(0)
    assert shoulderAngle(stable_landmarks) == pytest.approx(90)
    assert elbowAngle(stable_landmarks) == pytest.approx(90)

    measurements = calculate_fit_angles(bottom_landmarks, top_landmarks, stable_landmarks)
    assert set(measurements) == {
        "kneeAngleBottom",
        "hipAngleTop",
        "torsoAngle",
        "shoulderAngle",
        "elbowAngle",
    }


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_coordinates_cannot_become_real_angles(value):
    with pytest.raises(InvalidAngleError):
        calculate_angle((value, 0), (0, 0), (1, 1))
    with pytest.raises(InvalidAngleError):
        torsoAngle({"hip": (0, 0), "shoulder": (1, value)})
