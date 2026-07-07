from app.api.fits import _measurement_response, _pose_results_match_selection
from app.schemas import MeasurementValue, SelectedFrameIds, TargetRange
from app.services.analysis_service import ANALYSIS_VERSION
from tests.factories import (
    BOTTOM_FRAME_ID,
    STABLE_FRAME_ID,
    TOP_FRAME_ID,
    bottom_landmarks,
    make_fit_session,
    make_pose_result,
    stable_landmarks,
    top_landmarks,
)


def test_measurement_response_keeps_confidence_and_strips_internal_fields():
    measurement = MeasurementValue(
        value=143.0,
        unit="degrees",
        frameId="frame_001",
        status="within_range",
        targetRange=TargetRange(min=138, max=150),
        targetMin=138,
        targetMax=150,
        confidence="medium",
    )

    response = _measurement_response(measurement)

    assert response.confidence == "medium"
    assert response.targetRange is not None
    assert response.frameId is None
    assert response.targetMin is None
    assert response.targetMax is None


def _session_with_selected_frames():
    fit_session = make_fit_session()
    return fit_session.model_copy(
        update={
            "selectedFrames": SelectedFrameIds(
                bottom=BOTTOM_FRAME_ID,
                top=TOP_FRAME_ID,
                stable=STABLE_FRAME_ID,
            )
        }
    )


def _pose_results(analysis_version):
    return [
        make_pose_result("bottom", BOTTOM_FRAME_ID, bottom_landmarks(), analysis_version=analysis_version),
        make_pose_result("top", TOP_FRAME_ID, top_landmarks(), analysis_version=analysis_version),
        make_pose_result("stable", STABLE_FRAME_ID, stable_landmarks(), analysis_version=analysis_version),
    ]


def test_pose_results_reused_only_for_current_analysis_version():
    fit_session = _session_with_selected_frames()

    assert _pose_results_match_selection(fit_session, _pose_results(ANALYSIS_VERSION))
    assert not _pose_results_match_selection(fit_session, _pose_results(None))
    assert not _pose_results_match_selection(fit_session, _pose_results("0.0.1"))


def test_pose_results_do_not_match_different_frame_selection():
    fit_session = _session_with_selected_frames()
    pose_results = _pose_results(ANALYSIS_VERSION)
    pose_results[0] = pose_results[0].model_copy(update={"frameId": "frame_999"})

    assert not _pose_results_match_selection(fit_session, pose_results)


def test_pose_results_empty_list_does_not_match():
    fit_session = _session_with_selected_frames()

    assert not _pose_results_match_selection(fit_session, [])
