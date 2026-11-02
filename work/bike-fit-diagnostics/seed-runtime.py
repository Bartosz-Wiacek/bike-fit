import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))
from app.schemas import CreateFitSessionRequest, ExtractedFrame, VideoAsset
from app.services.storage_service import StorageService

storage = StorageService(data_dir=HERE / "runtime/data")
fit = storage.create_fit_session(CreateFitSessionRequest(bikeType="triathlon_aero", goal="balanced", notes="Diagnostic replay of IMG_8666; original selection unknown"))
meta = json.loads((HERE / "user-video/metadata.json").read_text())
fit = storage.attach_video(fit, VideoAsset(id="video_diagnostic", storagePath=meta["sourcePath"], **meta["videoServiceMetadata"]))
frames = []
for payload in json.loads((HERE / "user-video/extracted-frames.json").read_text()):
    payload["fitSessionId"] = fit.id
    payload["imageUrl"] = f"/static/fits/{fit.id}/frames/{payload['id']}.jpg"
    link = HERE / "runtime/uploads" / fit.id / "frames" / f"{payload['id']}.jpg"
    link.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(payload["imagePath"], link)
    frames.append(ExtractedFrame.model_validate(payload))
storage.attach_extracted_frames(fit, frames)
(HERE / "runtime-session.json").write_text(json.dumps({"fitId": fit.id, "assumption": "triathlon_aero / balanced; diagnostic selection, not original"}, indent=2))
print(fit.id)
