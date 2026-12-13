from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

BikeType = Literal["road", "triathlon_aero"]
FitGoal = Literal["comfort", "balanced", "performance"]
FitSessionStatus = Literal[
    "created",
    "video_uploaded",
    "frames_extracted",
    "frames_selected",
    "analyzing",
    "completed",
    "failed",
]
FrameType = Literal["bottom", "top", "stable"]
MeasurementStatus = Literal[
    "below_range",
    "within_range",
    "above_range",
    "informational",
    "invalid",
]
MeasurementConfidence = Literal["high", "medium", "low"]
RecommendationArea = Literal[
    "saddle_height",
    "hip_closure",
    "reach",
    "torso_position",
    "elbow_position",
    "recording_quality",
]
RecommendationSeverity = Literal["info", "low", "medium", "high"]
ReportStatus = Literal["good", "needs_adjustment", "low_confidence", "failed"]
FitReportStatus = Literal["completed", "failed"]
MeasurementName = Literal[
    "kneeAngleBottom",
    "hipAngleTop",
    "torsoAngle",
    "shoulderAngle",
    "elbowAngle",
]


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CreateFitSessionRequest(APIModel):
    bikeType: BikeType
    goal: FitGoal
    notes: str | None = Field(default=None, max_length=2000)


class VideoAsset(APIModel):
    id: str
    fitSessionId: str | None = None
    originalFilename: str | None = None
    filename: str | None = None
    storagePath: str | None = None
    mimeType: str | None = None
    sizeBytes: int | None = None
    durationSeconds: float | None = None
    fps: float | None = None
    width: int | None = None
    height: int | None = None
    createdAt: datetime | None = None


class VideoAssetResponse(APIModel):
    id: str
    filename: str
    durationSeconds: float | None = None
    fps: float | None = None
    width: int | None = None
    height: int | None = None


class SelectedFrameIds(APIModel):
    bottom: str
    top: str
    stable: str


class FitSession(APIModel):
    reportVersion: str | None = None
    id: str
    bikeType: BikeType
    goal: FitGoal
    status: FitSessionStatus
    notes: str | None = None
    createdAt: datetime
    updatedAt: datetime | None = None
    video: VideoAsset | None = None
    selectedFrames: SelectedFrameIds | None = None


class FitSessionResponse(APIModel):
    id: str
    bikeType: BikeType
    goal: FitGoal
    status: FitSessionStatus
    notes: str | None = None
    createdAt: datetime
    updatedAt: datetime | None = None
    video: VideoAssetResponse | None = None
    selectedFrames: SelectedFrameIds | None = None
    frames: list["ExtractedFrameResponse"] | None = None

    @classmethod
    def from_fit_session(
        cls,
        fit_session: FitSession,
        frames: list["ExtractedFrame"] | None = None,
    ) -> "FitSessionResponse":
        video = None
        if fit_session.video is not None:
            video = VideoAssetResponse(
                id=fit_session.video.id,
                filename=fit_session.video.filename or fit_session.video.originalFilename or "video",
                durationSeconds=fit_session.video.durationSeconds,
                fps=fit_session.video.fps,
                width=fit_session.video.width,
                height=fit_session.video.height,
            )

        return cls(
            id=fit_session.id,
            bikeType=fit_session.bikeType,
            goal=fit_session.goal,
            status=fit_session.status,
            notes=fit_session.notes,
            createdAt=fit_session.createdAt,
            updatedAt=fit_session.updatedAt,
            video=video,
            selectedFrames=fit_session.selectedFrames,
            frames=[
                ExtractedFrameResponse(
                    id=frame.id,
                    timestampSeconds=frame.timestampSeconds,
                    imageUrl=frame.imageUrl,
                )
                for frame in frames
            ]
            if frames is not None
            else None,
        )


class UploadVideoResponse(APIModel):
    fitId: str
    video: VideoAssetResponse
    status: Literal["video_uploaded"]


class ExtractFramesRequest(APIModel):
    frameCount: int = Field(default=24, ge=1, le=30)


class ExtractedFrame(APIModel):
    id: str
    fitSessionId: str | None = None
    videoId: str | None = None
    timestampSeconds: float
    imagePath: str | None = None
    imageUrl: str
    width: int | None = None
    height: int | None = None
    createdAt: datetime | None = None


class ExtractedFrameResponse(APIModel):
    id: str
    timestampSeconds: float
    imageUrl: str


class ExtractFramesResponse(APIModel):
    fitId: str
    status: Literal["frames_extracted"]
    frames: list[ExtractedFrameResponse]


class SelectedFrames(APIModel):
    fitSessionId: str
    bottomFrameId: str
    topFrameId: str
    stableFrameId: str
    createdAt: datetime | None = None
    updatedAt: datetime | None = None


class SaveSelectedFramesRequest(APIModel):
    bottomFrameId: str
    topFrameId: str
    stableFrameId: str


class SaveSelectedFramesResponse(APIModel):
    fitId: str
    status: Literal["frames_selected"]
    selectedFrames: SelectedFrameIds


class PoseLandmark(APIModel):
    name: str
    x: float
    y: float
    z: float | None = None
    visibility: float | None = None
    presence: float | None = None


class PoseResult(APIModel):
    id: str
    fitSessionId: str
    frameId: str
    frameType: FrameType
    modelName: str
    landmarks: list[PoseLandmark]
    averageConfidence: float
    valid: bool
    warnings: list[str]
    selectedSide: str | None = None
    analysisVersion: str | None = None
    overlayImagePath: str | None = None
    overlayImageUrl: str | None = None
    createdAt: datetime


class AnalyzeFitResponse(APIModel):
    fitId: str
    status: Literal["completed", "failed"]
    reportId: str


class TargetRange(APIModel):
    min: float
    max: float


class MeasurementValue(APIModel):
    value: float
    unit: Literal["degrees"]
    frameId: str | None = None
    status: MeasurementStatus
    targetRange: TargetRange | None = None
    targetMin: float | None = None
    targetMax: float | None = None
    confidence: MeasurementConfidence | None = None


class FitMeasurement(APIModel):
    id: str | None = None
    fitSessionId: str | None = None
    kneeAngleBottom: MeasurementValue
    hipAngleTop: MeasurementValue
    torsoAngle: MeasurementValue
    shoulderAngle: MeasurementValue
    elbowAngle: MeasurementValue
    createdAt: datetime | None = None


class Recommendation(APIModel):
    id: str | None = None
    fitSessionId: str | None = None
    area: RecommendationArea
    severity: RecommendationSeverity
    message: str
    nextAction: str | None = None
    relatedMeasurement: MeasurementName | None = None
    createdAt: datetime | None = None


class ReportWarning(APIModel):
    code: str
    message: str


class ReportSummary(APIModel):
    status: ReportStatus
    message: str


class FitReportFrame(APIModel):
    frameId: str
    imageUrl: str
    overlayImageUrl: str | None = None


class FitReportFrames(APIModel):
    bottom: FitReportFrame
    top: FitReportFrame
    stable: FitReportFrame


class FitReport(APIModel):
    id: str | None = None
    fitId: str | None = None
    fitSessionId: str | None = None
    bikeType: BikeType | None = None
    goal: FitGoal | None = None
    status: FitReportStatus | None = None
    summaryStatus: ReportStatus | None = None
    summaryMessage: str | None = None
    summary: ReportSummary | None = None
    selectedSide: str | None = None
    measurements: FitMeasurement
    recommendations: list[Recommendation]
    warnings: list[ReportWarning]
    frames: FitReportFrames | None = None
    createdAt: datetime | None = None


class APIError(APIModel):
    code: str
    message: str
    details: dict[str, Any]


class APIErrorResponse(APIModel):
    error: APIError


class CompareMeasurementDifference(APIModel):
    before: float
    after: float
    change: float
    unit: Literal["degrees"]


class CompareSessionsResponse(APIModel):
    beforeFitId: str
    afterFitId: str
    differences: dict[MeasurementName, CompareMeasurementDifference] = Field(default_factory=dict)
    summary: str
