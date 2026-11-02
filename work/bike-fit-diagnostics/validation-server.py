"""Diagnostic-only isolation of the existing app; no production services changed."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ["STORAGE_PROVIDER"] = "local"
from app.main import app
from app.api import fits
from app.services.storage_service import StorageService
from app.services.video_service import VideoService
from app.services.frame_service import FrameService
from app.services.analysis_service import AnalysisService
from app.services.pose_service import PoseService
from app.services.report_service import ReportService
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent / "validation" / "runtime"
(BASE / "uploads").mkdir(parents=True, exist_ok=True)
fits.storage_service = StorageService(data_dir=BASE / "data")
fits.video_service = VideoService(upload_dir=BASE / "uploads")
fits.video_service.backend_dir = BASE
fits.frame_service = FrameService(upload_dir=BASE / "uploads")
fits.frame_service.backend_dir = BASE
fits.analysis_service = AnalysisService(pose_service=PoseService())
fits.analysis_service.backend_dir = BASE
fits.report_service = ReportService(backend_dir=BASE)
original_detect = fits.analysis_service.pose_service.detect_landmarks
def counted_detect(path):
    import hashlib
    import json
    print(json.dumps({"diagnosticInference": str(path), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}), flush=True)
    return original_detect(path)
fits.analysis_service.pose_service.detect_landmarks = counted_detect
for route in app.routes:
    if route.path == "/static/fits":
        route.app = StaticFiles(directory=BASE / "uploads")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8104)
