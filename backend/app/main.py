from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.errors import APIErrorException, api_error_exception_handler, validation_exception_handler
from app.api.fits import router as fits_router

app = FastAPI(title="Bike Fit Analyzer API")
backend_dir = Path(__file__).resolve().parents[1]
uploads_dir = backend_dir / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(APIErrorException, api_error_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.mount("/static/fits", StaticFiles(directory=uploads_dir), name="fit-static-files")
app.include_router(fits_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
