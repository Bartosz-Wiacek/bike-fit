import logging
import re

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from app.api.errors import (
    APIErrorException,
    api_error_exception_handler,
    error_payload,
    validation_exception_handler,
)
from app.api.fits import object_storage, video_service
from app.api.fits import router as fits_router
from app.core.config import allowed_origins
from app.services.video_service import max_video_size_bytes, max_video_size_mb

logger = logging.getLogger("bike_fit")

# Allow a little headroom over the raw file size for multipart boundaries and
# part headers; the per-chunk guard in VideoService still enforces the exact
# limit on the stored file.
UPLOAD_SIZE_TOLERANCE_BYTES = 1024 * 1024

app = FastAPI(title="Bike Fit Analyzer API")
uploads_dir = video_service.upload_dir

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def reject_oversized_uploads(request: Request, call_next):
    # Reject an over-limit video upload from its Content-Length before the body
    # is buffered to a temp file, so a huge upload cannot exhaust the disk.
    if request.method == "POST" and request.url.path.endswith("/video"):
        content_length = request.headers.get("content-length")
        if not content_length or not content_length.isdecimal() or request.headers.get("transfer-encoding"):
            return JSONResponse(
                status_code=411,
                content=error_payload("INVALID_VIDEO", "Upload with a valid Content-Length.", {}),
            )
        limit = max_video_size_bytes() + UPLOAD_SIZE_TOLERANCE_BYTES
        if len(content_length) > 20 or int(content_length) > limit:
            return JSONResponse(
                status_code=413,
                content=error_payload(
                    "VIDEO_TOO_LARGE",
                    "The uploaded video exceeds the maximum allowed size.",
                    {"maxSizeMb": max_video_size_mb()},
                ),
            )

    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error handling %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content=error_payload("INTERNAL_ERROR", "An unexpected error occurred.", {}),
    )


app.add_exception_handler(APIErrorException, api_error_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)


@app.get(
    "/static/fits/{fit_id}/{media_kind}/{filename}",
    include_in_schema=False,
)
def private_fit_media(
    fit_id: str,
    media_kind: str,
    filename: str,
):
    if (
        not _is_safe_fit_id(fit_id)
        or media_kind not in {"frames", "overlays"}
        or not _is_allowed_media_filename(media_kind, filename)
    ):
        raise APIErrorException(
            code="MEDIA_NOT_FOUND",
            message="Fit media was not found.",
            status_code=404,
            details={"fitId": fit_id},
        )

    if object_storage is None:
        path = uploads_dir / fit_id / media_kind / filename
        if not path.is_file() or path.resolve() != uploads_dir.resolve() / fit_id / media_kind / filename:
            raise APIErrorException("MEDIA_NOT_FOUND", "Fit media was not found.", 404)
        return FileResponse(path, media_type="image/jpeg")

    object_key = f"fits/{fit_id}/{media_kind}/{filename}"
    return RedirectResponse(
        object_storage.signed_download_url(object_key),
        status_code=307,
    )


app.include_router(fits_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _is_safe_fit_id(value: str) -> bool:
    return bool(value) and all(character.isalnum() or character in {"_", "-"} for character in value)


def _is_allowed_media_filename(media_kind: str, filename: str) -> bool:
    if media_kind == "frames":
        return re.fullmatch(r"frame_[0-9]{3}\.jpg", filename) is not None
    if media_kind == "overlays":
        return filename in {"bottom.jpg", "top.jpg", "stable.jpg"} or (
            re.fullmatch(r"frame_[0-9]{3}\.jpg", filename) is not None
        )
    return False
