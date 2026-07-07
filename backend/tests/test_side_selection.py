import pytest

from app.services.side_selection import (
    BOTH_SIDES_LOW_CONFIDENCE,
    REQUIRED_SIDE_LANDMARKS,
    select_session_side,
)


def side_visibilities(left: float, right: float, missing: tuple[str, ...] = ()) -> dict[str, float]:
    frame = {}
    for landmark_name in REQUIRED_SIDE_LANDMARKS:
        if f"left_{landmark_name}" not in missing:
            frame[f"left_{landmark_name}"] = left
        if f"right_{landmark_name}" not in missing:
            frame[f"right_{landmark_name}"] = right
    return frame


def test_selects_left_when_left_average_higher():
    selection = select_session_side([side_visibilities(0.9, 0.5)] * 3)

    assert selection.side == "left"
    assert selection.leftConfidence == pytest.approx(0.9)
    assert selection.rightConfidence == pytest.approx(0.5)
    assert selection.warnings == []


def test_selects_right_when_right_average_higher():
    selection = select_session_side([side_visibilities(0.4, 0.85)] * 3)

    assert selection.side == "right"
    assert selection.warnings == []


def test_tie_prefers_left():
    selection = select_session_side([side_visibilities(0.7, 0.7)] * 3)

    assert selection.side == "left"


def test_no_detected_frames_returns_no_side():
    selection = select_session_side([{}, {}, {}])

    assert selection.side is None
    assert selection.warnings == []


def test_both_sides_zero_returns_no_side_with_warning():
    selection = select_session_side([side_visibilities(0.0, 0.0)] * 3)

    assert selection.side is None
    assert BOTH_SIDES_LOW_CONFIDENCE in selection.warnings


def test_both_sides_low_selects_best_side_with_warning():
    selection = select_session_side([side_visibilities(0.5, 0.55)] * 3)

    assert selection.side == "right"
    assert BOTH_SIDES_LOW_CONFIDENCE in selection.warnings


def test_selection_is_global_across_frames_not_per_frame():
    frames = [
        side_visibilities(0.9, 0.3),
        side_visibilities(0.9, 0.3),
        side_visibilities(0.2, 0.95),
    ]
    selection = select_session_side(frames)

    # The last frame alone favors the right side, but the session as a whole
    # is clearly a left-side recording.
    assert selection.side == "left"
    assert selection.leftConfidence == pytest.approx((0.9 + 0.9 + 0.2) / 3)
    assert selection.rightConfidence == pytest.approx((0.3 + 0.3 + 0.95) / 3)


def test_undetected_frame_is_excluded_from_averages():
    frames = [{}, side_visibilities(0.9, 0.5), side_visibilities(0.9, 0.5)]
    selection = select_session_side(frames)

    assert selection.side == "left"
    assert selection.leftConfidence == pytest.approx(0.9)


def test_missing_required_landmark_counts_as_zero():
    frames = [side_visibilities(0.9, 0.9, missing=("right_ankle",))] * 3
    selection = select_session_side(frames)

    assert selection.side == "left"
    assert selection.rightConfidence == pytest.approx(0.9 * 5 / 6)
