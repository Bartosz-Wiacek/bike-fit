import pytest

from app.api import fits
from app.api.errors import APIErrorException
from app.api.fits import _measurement_response, _pose_results_match_selection
from app.schemas import CreateFitSessionRequest, MeasurementValue, SelectedFrameIds, TargetRange
from app.services.analysis_service import ANALYSIS_VERSION
from app.services.report_service import ReportService
from app.services.storage_service import StorageService
from tests.factories import (
    BOTTOM_FRAME_ID,
    STABLE_FRAME_ID,
    TOP_FRAME_ID,
    bottom_landmarks,
    make_fit_session,
    make_frames,
    make_pose_result,
    make_pose_results,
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


def test_lite_engine_pose_cache_is_rejected_after_full_model_upgrade():
    # A saved, otherwise matching Lite analysis must run inference again.
    fit_session = _session_with_selected_frames()

    assert not _pose_results_match_selection(fit_session, _pose_results("0.2.0"))


def test_pose_results_empty_list_does_not_match():
    fit_session = _session_with_selected_frames()

    assert not _pose_results_match_selection(fit_session, [])


MEASUREMENT_NAMES = (
    "kneeAngleBottom", "hipAngleTop", "torsoAngle", "shoulderAngle", "elbowAngle",
)


@pytest.fixture
def comparison_reports(tmp_path, monkeypatch):
    store = StorageService(data_dir=tmp_path)
    monkeypatch.setattr(fits, "storage_service", store)
    reports = []
    for _ in range(2):
        session = store.create_fit_session(CreateFitSessionRequest(bikeType="road", goal="balanced"))
        poses = make_pose_results()
        # Uniform scaling/translation keeps the known angles inside the image.
        for pose in poses:
            for point in pose.landmarks:
                point.x = 0.2 + point.x * 0.25
                point.y = 0.25 + point.y * 0.25
        frames = make_frames(dims={frame_id: (1000, 1000) for frame_id in (
            BOTTOM_FRAME_ID, TOP_FRAME_ID, STABLE_FRAME_ID,
        )})
        report = ReportService().build_report(session, frames, poses)
        store.attach_report(session, report)
        reports.append((session, report, frames, poses))
    return store, reports


@pytest.mark.parametrize("side", [0, 1])
def test_compare_excludes_missing_ankle_sentinel(comparison_reports, side):
    store, reports = comparison_reports
    session, _, frames, poses = reports[side]
    poses[0].landmarks = [point for point in poses[0].landmarks if point.name != "ankle"]
    invalid_report = ReportService().build_report(session, frames, poses)
    assert invalid_report.summary.status == "failed"
    assert invalid_report.measurements.kneeAngleBottom.status == "invalid"
    assert invalid_report.measurements.kneeAngleBottom.value == 0
    store.attach_report(session, invalid_report)

    result = fits.compare_fit_sessions(reports[0][0].id, reports[1][0].id)

    assert set(result.differences) == set(MEASUREMENT_NAMES) - {"kneeAngleBottom"}
    assert all(difference.change == 0 for difference in result.differences.values())
    assert result.summary == "The two reports have the same shared measurement values."


@pytest.mark.parametrize("name", MEASUREMENT_NAMES)
@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize("invalid_value", [0.0, 145.0])
def test_compare_filters_invalid_status_in_stored_reports(comparison_reports, name, side, invalid_value):
    store, reports = comparison_reports
    session, report, _, _ = reports[side]
    measurement = getattr(report.measurements, name)
    # Invalid measurements can retain a nonzero computed value as well as zero.
    setattr(report.measurements, name, measurement.model_copy(update={"value": invalid_value, "status": "invalid"}))
    store.attach_report(session, report)
    stored_bytes = {path: path.read_bytes() for path in store.data_dir.rglob("*.json")}

    result = fits.compare_fit_sessions(reports[0][0].id, reports[1][0].id)

    assert set(result.differences) == set(MEASUREMENT_NAMES) - {name}
    assert all(difference.change == 0 for difference in result.differences.values())
    # Comparison fixes existing reports at read time, without rewriting them.
    assert stored_bytes == {path: path.read_bytes() for path in store.data_dir.rglob("*.json")}


def test_compare_without_shared_valid_measurements_returns_existing_error(comparison_reports):
    store, reports = comparison_reports
    for index, name in enumerate(MEASUREMENT_NAMES):
        session, report, _, _ = reports[index % 2]
        getattr(report.measurements, name).status = "invalid"
        store.attach_report(session, report)

    with pytest.raises(APIErrorException) as error:
        fits.compare_fit_sessions(reports[0][0].id, reports[1][0].id)

    assert error.value.status_code == 400
    assert error.value.code == "REPORT_INCOMPLETE"
    assert error.value.details == {"beforeFitId": reports[0][0].id, "afterFitId": reports[1][0].id}


def test_compare_keeps_valid_zero_and_signed_rounded_changes(comparison_reports):
    store, reports = comparison_reports
    for index, (session, report, _, _) in enumerate(reports):
        report.measurements.torsoAngle.value = 0.0 if index == 0 else 12.34
        report.measurements.kneeAngleBottom.value = 145.0 if index == 0 else 140.06
        store.attach_report(session, report)

    result = fits.compare_fit_sessions(reports[0][0].id, reports[1][0].id)

    assert set(result.differences) == set(MEASUREMENT_NAMES)
    assert result.differences["torsoAngle"].model_dump() == {
        "before": 0.0, "after": 12.34, "change": 12.3, "unit": "degrees",
    }
    assert result.differences["kneeAngleBottom"].change == -4.9
    assert result.summary == "The second recording changed 2 shared measurements."
