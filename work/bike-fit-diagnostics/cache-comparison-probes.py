"""Isolated HTTP/service reproduction; synthetic coordinates, no inference."""
import json
import os
import sys
import urllib.request
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))
os.environ["STORAGE_PROVIDER"] = "local"
from app.api import fits
from app.schemas import CreateFitSessionRequest, SelectedFrameIds, VideoAsset
from app.services.storage_service import StorageService
from app.services.report_service import ReportService
from app.services.frame_service import FrameService
from app.services.analysis_service import ANALYSIS_VERSION
from tests.factories import make_frames, make_pose_results

storage = StorageService(data_dir=HERE / "runtime/data")
fits.storage_service = storage
report_service = ReportService(backend_dir=HERE)
def http(path, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request("http://127.0.0.1:8000" + path, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.status, json.load(response)

def seed(missing=False):
    fit = storage.create_fit_session(CreateFitSessionRequest(bikeType="road", goal="balanced"))
    fit = storage.attach_video(fit, VideoAsset(id="original", storagePath="unused"))
    frames = make_frames()
    fit = storage.attach_extracted_frames(fit, frames)
    fit = fit.model_copy(update={"selectedFrames": SelectedFrameIds(bottom="frame_001", top="frame_002", stable="frame_003")})
    storage._write_fit_session(fit)
    poses = make_pose_results()
    if missing:
        poses[0].landmarks = [p for p in poses[0].landmarks if p.name != "ankle"]
    for pose in poses:
        pose.analysisVersion = ANALYSIS_VERSION
    storage.attach_pose_results(fit, poses)
    report = report_service.build_report(fit, frames, poses)
    storage.attach_report(fit, report)
    return fit, frames, poses, report

fit, frames, poses, report = seed()
selection = {"bottomFrameId": "frame_002", "topFrameId": "frame_001", "stableFrameId": "frame_003"}
saved_status, saved = http(f"/fits/{fit.id}/selected-frames", selection)
stale_status, stale_report = http(f"/fits/{fit.id}/report")
after_reselection = {"saveStatus": saved_status, "reportStatus": stale_status,
                    "sessionBottom": storage.get_fit_session(fit.id).selectedFrames.bottom,
                    "reportBottom": stale_report["frames"]["bottom"]["frameId"]}
fit2, frames2, poses2, report2 = seed()
replaced = storage.attach_video(fit2, VideoAsset(id="replacement", storagePath="different-video"))
replaced = storage.attach_extracted_frames(replaced, frames2)
collision = {"newVideoId": replaced.video.id, "poseCacheStillMatches": fits._pose_results_match_selection(replaced, poses2),
             "oldReportStillAvailable": http(f"/fits/{fit2.id}/report")[0]}
invalid_fit, _, _, _ = seed(missing=True)
comparison_status, comparison = http("/fits/compare?" + urllib.parse.urlencode({"beforeFitId": invalid_fit.id, "afterFitId": fit2.id}))
indices = FrameService()._candidate_frame_indices(751, 24)
sampling = {"totalFrames": 751, "fps": 30, "cadenceRpm": 60, "indices": indices,
            "phasesDegrees": [round(((i/30)*60/60 % 1)*360, 4) for i in indices]}
out = {"reselectionStaleReport": after_reselection, "sameIdNewContentCache": collision,
       "failedReportComparison": {"httpStatus": comparison_status, "invalidBefore": storage.get_report(invalid_fit.id).summary.status, "knee": comparison["differences"]["kneeAngleBottom"]},
       "uniformSamplingAlias": sampling}
(HERE / "cache-comparison-probes.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
