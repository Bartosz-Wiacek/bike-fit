import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.errors import (
    APIErrorException,
    api_error_exception_handler,
    error_payload,
    validation_exception_handler,
)
from app.api.fits import router as fits_router
from app.core.config import allowed_origins
from app.services.video_service import max_video_size_bytes, max_video_size_mb

logger = logging.getLogger("bike_fit")

# Allow a little headroom over the raw file size for multipart boundaries and
# part headers; the per-chunk guard in VideoService still enforces the exact
# limit on the stored file.
UPLOAD_SIZE_TOLERANCE_BYTES = 1024 * 1024

app = FastAPI(title="Bike Fit Analyzer API")
backend_dir = Path(__file__).resolve().parents[1]
uploads_dir = backend_dir / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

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
        if content_length is not None:
            try:
                declared_bytes = int(content_length)
            except ValueError:
                declared_bytes = None
            if declared_bytes is not None and declared_bytes > max_video_size_bytes() + UPLOAD_SIZE_TOLERANCE_BYTES:
                return JSONResponse(
                    status_code=413,
                    content=error_payload(
                        "VIDEO_TOO_LARGE",
                        "The uploaded video exceeds the maximum allowed size.",
                        {"maxSizeMb": max_video_size_mb()},
                    ),
                )

    return await call_next(request)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error handling %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content=error_payload("INTERNAL_ERROR", "An unexpected error occurred.", {}),
    )


app.add_exception_handler(APIErrorException, api_error_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)
app.mount("/static/fits", StaticFiles(directory=uploads_dir), name="fit-static-files")
app.include_router(fits_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
