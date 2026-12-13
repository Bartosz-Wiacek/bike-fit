from fastapi import APIRouter, Query, UploadFile

from app.api.errors import APIErrorException
from app.schemas import (
    AnalyzeFitResponse,
    CompareMeasurementDifference,
    CompareSessionsResponse,
    CreateFitSessionRequest,
    ExtractedFrameResponse,
    ExtractFramesRequest,
    ExtractFramesResponse,
    FitMeasurement,
    FitReport,
    FitSessionResponse,
    MeasurementName,
    MeasurementValue,
    PoseResult,
    Recommendation,
    SaveSelectedFramesRequest,
    SaveSelectedFramesResponse,
    SelectedFrameIds,
    UploadVideoResponse,
    VideoAssetResponse,
)
from app.services.analysis_service import ANALYSIS_VERSION, AnalysisService
from app.services.frame_service import FrameService
from app.services.object_storage_service import configured_object_storage
from app.services.pose_service import PoseService
from app.services.report_service import ReportService
from app.services.storage_service import StorageService
from app.services.video_service import VideoService

router = APIRouter(prefix="/fits", tags=["fits"])
object_storage = configured_object_storage()
storage_service = StorageService(object_storage=object_storage)
video_service = VideoService(object_storage=object_storage)
frame_service = FrameService(upload_dir=video_service.upload_dir, object_storage=object_storage)
analysis_service = AnalysisService(
    pose_service=PoseService(),
    object_storage=object_storage,
)
report_service = ReportService(object_storage=object_storage)


@router.post("", response_model=FitSessionResponse, response_model_exclude_none=True)
def create_fit_session(request: CreateFitSessionRequest) -> FitSessionResponse:
    return FitSessionResponse.from_fit_session(storage_service.create_fit_session(request))


@router.post("/{fit_id}/video", response_model=UploadVideoResponse, response_model_exclude_none=True)
def upload_video(fit_id: str, file: UploadFile) -> UploadVideoResponse:
    fit_session = _get_existing_fit_session(fit_id)
    video = video_service.save_upload(fit_id, file)
    updated_fit_session = storage_service.attach_video(fit_session, video)

    return UploadVideoResponse(
        fitId=updated_fit_session.id,
        status="video_uploaded",
        video=VideoAssetResponse(
            id=video.id,
            filename=video.filename or video.originalFilename or "video",
            durationSeconds=video.durationSeconds,
            fps=video.fps,
            width=video.width,
            height=video.height,
        ),
    )


@router.post("/{fit_id}/extract-frames", response_model=ExtractFramesResponse, response_model_exclude_none=True)
def extract_frames(fit_id: str, request: ExtractFramesRequest) -> ExtractFramesResponse:
    fit_session = _get_existing_fit_session(fit_id)
    frames = frame_service.extract_candidate_frames(fit_session, request.frameCount)
    updated_fit_session = storage_service.attach_extracted_frames(fit_session, frames)

    return ExtractFramesResponse(
        fitId=updated_fit_session.id,
        status="frames_extracted",
        frames=[
            ExtractedFrameResponse(
                id=frame.id,
                timestampSeconds=frame.timestampSeconds,
                imageUrl=frame.imageUrl,
            )
            for frame in frames
        ],
    )


@router.post(
    "/{fit_id}/selected-frames",
    response_model=SaveSelectedFramesResponse,
    response_model_exclude_none=True,
)
def save_selected_frames(
    fit_id: str,
    request: SaveSelectedFramesRequest,
) -> SaveSelectedFramesResponse:
    fit_session = _get_existing_fit_session(fit_id)
    frames = storage_service.get_extracted_frames(fit_session.id)
    if not frames:
        raise APIErrorException(
            code="FRAMES_NOT_EXTRACTED",
            message="Candidate frames have not been extracted for this fit session.",
            status_code=400,
            details={"fitId": fit_session.id},
        )

    frame_ids = {frame.id for frame in frames}
    requested_frame_ids = {
        "bottomFrameId": request.bottomFrameId,
        "topFrameId": request.topFrameId,
        "stableFrameId": request.stableFrameId,
    }
    missing_frame_ids = {
        field_name: frame_id
        for field_name, frame_id in requested_frame_ids.items()
        if frame_id not in frame_ids
    }
    if missing_frame_ids:
        raise APIErrorException(
            code="SELECTED_FRAMES_MISSING",
            message="One or more selected frame IDs do not exist for this fit session.",
            status_code=400,
            details={"fitId": fit_session.id, "missingFrameIds": missing_frame_ids},
        )

    updated_fit_session = storage_service.attach_selected_frames(fit_session, request)
    selected_frames = updated_fit_session.selectedFrames or SelectedFrameIds(
        bottom=request.bottomFrameId,
        top=request.topFrameId,
        stable=request.stableFrameId,
    )
    return SaveSelectedFramesResponse(
        fitId=updated_fit_session.id,
        status="frames_selected",
        selectedFrames=selected_frames,
    )


@router.post("/{fit_id}/analyze", response_model=AnalyzeFitResponse, response_model_exclude_none=True)
def analyze_fit_session(fit_id: str) -> AnalyzeFitResponse:
    fit_session = _get_existing_fit_session(fit_id)
    _validate_video_uploaded(fit_session)
    frames = storage_service.get_extracted_frames(fit_session.id)
    if not frames:
        raise APIErrorException(
            code="FRAMES_NOT_EXTRACTED",
            message="Candidate frames have not been extracted for this fit session.",
            status_code=400,
            details={"fitId": fit_session.id},
        )

    _validate_selected_frames(fit_session, frames)
    try:
        pose_results = _get_or_create_pose_results(fit_session, frames)
        report = report_service.build_report(fit_session, frames, pose_results)
        updated_fit_session = storage_service.attach_report(fit_session, report)
    except Exception:
        storage_service.update_fit_session_status(fit_session, "failed")
        raise

    return AnalyzeFitResponse(
        fitId=updated_fit_session.id,
        status="failed" if updated_fit_session.status == "failed" else "completed",
        reportId=f"report_{updated_fit_session.id}",
    )


@router.get("/{fit_id}/report", response_model=FitReport, response_model_exclude_none=True)
def get_fit_report(fit_id: str) -> FitReport:
    fit_session = _get_existing_fit_session(fit_id)
    report = storage_service.get_report(fit_session.id)
    if report is None:
        raise APIErrorException(
            code="REPORT_NOT_FOUND",
            message="Analysis report was not found for this fit session.",
            status_code=404,
            details={"fitId": fit_session.id},
        )

    return _report_response(report)


@router.get("/compare", response_model=CompareSessionsResponse, response_model_exclude_none=True)
def compare_fit_sessions(
    beforeFitId: str = Query(...),
    afterFitId: str = Query(...),
) -> CompareSessionsResponse:
    before_report = _get_comparable_report(beforeFitId, "beforeFitId")
    after_report = _get_comparable_report(afterFitId, "afterFitId")
    differences = _measurement_differences(before_report.measurements, after_report.measurements)
    if not differences:
        raise APIErrorException(
            code="REPORT_INCOMPLETE",
            message="The selected reports do not share comparable measurements.",
            status_code=400,
            details={"beforeFitId": beforeFitId, "afterFitId": afterFitId},
        )

    return CompareSessionsResponse(
        beforeFitId=beforeFitId,
        afterFitId=afterFitId,
        differences=differences,
        summary=_comparison_summary(differences),
    )


@router.get("/{fit_id}", response_model=FitSessionResponse, response_model_exclude_none=True)
def get_fit_session(fit_id: str) -> FitSessionResponse:
    fit_session = _get_existing_fit_session(fit_id)
    return FitSessionResponse.from_fit_session(
        fit_session,
        frames=storage_service.get_extracted_frames(fit_session.id),
    )


def _get_existing_fit_session(fit_id: str):
    fit_session = storage_service.get_fit_session(fit_id)
    if fit_session is None:
        raise APIErrorException(
            code="FIT_NOT_FOUND",
            message="Fit session was not found.",
            status_code=404,
            details={"fitId": fit_id},
        )

    return fit_session


def _get_comparable_report(fit_id: str, field_name: str) -> FitReport:
    fit_session = _get_existing_fit_session(fit_id)
    report = storage_service.get_report(fit_session.id)
    if report is None:
        raise APIErrorException(
            code="REPORT_NOT_FOUND",
            message="Analysis report was not found for this fit session.",
            status_code=404,
            details={field_name: fit_id},
        )
    if report.measurements is None:
        raise APIErrorException(
            code="REPORT_INCOMPLETE",
            message="Analysis report does not contain measurements.",
            status_code=400,
            details={field_name: fit_id},
        )

    return report


def _measurement_differences(
    before_measurements: FitMeasurement,
    after_measurements: FitMeasurement,
) -> dict[MeasurementName, CompareMeasurementDifference]:
    differences: dict[MeasurementName, CompareMeasurementDifference] = {}
    measurement_names: tuple[MeasurementName, ...] = (
        "kneeAngleBottom",
        "hipAngleTop",
        "torsoAngle",
        "shoulderAngle",
        "elbowAngle",
    )
    for measurement_name in measurement_names:
        before = getattr(before_measurements, measurement_name, None)
        after = getattr(after_measurements, measurement_name, None)
        if before is None or after is None:
            continue
        # Invalid values can be failure sentinels or rejected computed angles,
        # rather than measurements. This also applies to stored legacy reports.
        if before.status == "invalid" or after.status == "invalid":
            continue

        differences[measurement_name] = CompareMeasurementDifference(
            before=before.value,
            after=after.value,
            change=round(after.value - before.value, 1),
            unit="degrees",
        )

    return differences


def _comparison_summary(differences: dict[MeasurementName, CompareMeasurementDifference]) -> str:
    changed_measurements = [
        measurement_name
        for measurement_name, difference in differences.items()
        if difference.change != 0
    ]
    if not changed_measurements:
        return "The two reports have the same shared measurement values."

    return (
        f"The second recording changed {len(changed_measurements)} shared measurement"
        f"{'' if len(changed_measurements) == 1 else 's'}."
    )


def _validate_video_uploaded(fit_session) -> None:
    if fit_session.video is None:
        raise APIErrorException(
            code="VIDEO_NOT_FOUND",
            message="Fit session does not have an uploaded video.",
            status_code=400,
            details={"fitId": fit_session.id},
        )


def _validate_selected_frames(fit_session, frames) -> None:
    if fit_session.selectedFrames is None:
        raise APIErrorException(
            code="SELECTED_FRAMES_MISSING",
            message="Selected frames are required before running analysis.",
            status_code=400,
            details={"fitId": fit_session.id},
        )

    frame_ids = {frame.id for frame in frames}
    selected_frame_ids = {
        "bottomFrameId": fit_session.selectedFrames.bottom,
        "topFrameId": fit_session.selectedFrames.top,
        "stableFrameId": fit_session.selectedFrames.stable,
    }
    missing_frame_ids = {
        field_name: frame_id
        for field_name, frame_id in selected_frame_ids.items()
        if frame_id not in frame_ids
    }
    if missing_frame_ids:
        raise APIErrorException(
            code="SELECTED_FRAMES_MISSING",
            message="One or more selected frame IDs do not exist for this fit session.",
            status_code=400,
            details={"fitId": fit_session.id, "missingFrameIds": missing_frame_ids},
        )


def _get_or_create_pose_results(fit_session, frames) -> list[PoseResult]:
    pose_results = storage_service.get_pose_results(fit_session.id)
    if _pose_results_match_selection(fit_session, pose_results):
        return pose_results

    pose_results = analysis_service.analyze_selected_frames(fit_session, frames)
    storage_service.attach_pose_results(fit_session, pose_results)
    return pose_results


def _pose_results_match_selection(fit_session, pose_results: list[PoseResult]) -> bool:
    if fit_session.selectedFrames is None:
        return False

    expected = {
        "bottom": fit_session.selectedFrames.bottom,
        "top": fit_session.selectedFrames.top,
        "stable": fit_session.selectedFrames.stable,
    }
    if any(result.analysisVersion != ANALYSIS_VERSION for result in pose_results):
        return False

    actual = {result.frameType: result.frameId for result in pose_results}
    return all(actual.get(frame_type) == frame_id for frame_type, frame_id in expected.items())


def _report_response(report: FitReport) -> FitReport:
    measurements = _measurements_response(report.measurements)
    return report.model_copy(
        update={
            "id": None,
            "fitSessionId": None,
            "status": None,
            "summaryStatus": None,
            "summaryMessage": None,
            "measurements": measurements,
            "recommendations": [_recommendation_response(recommendation) for recommendation in report.recommendations],
            "createdAt": None,
        }
    )


def _measurements_response(measurements: FitMeasurement) -> FitMeasurement:
    return measurements.model_copy(
        update={
            "id": None,
            "fitSessionId": None,
            "createdAt": None,
            "kneeAngleBottom": _measurement_response(measurements.kneeAngleBottom),
            "hipAngleTop": _measurement_response(measurements.hipAngleTop),
            "torsoAngle": _measurement_response(measurements.torsoAngle),
            "shoulderAngle": _measurement_response(measurements.shoulderAngle),
            "elbowAngle": _measurement_response(measurements.elbowAngle),
        }
    )


def _measurement_response(measurement: MeasurementValue) -> MeasurementValue:
    return measurement.model_copy(
        update={
            "frameId": None,
            "targetMin": None,
            "targetMax": None,
        }
    )


def _recommendation_response(recommendation: Recommendation) -> Recommendation:
    return recommendation.model_copy(
        update={
            "id": None,
            "fitSessionId": None,
            "relatedMeasurement": None,
            "createdAt": None,
        }
    )
