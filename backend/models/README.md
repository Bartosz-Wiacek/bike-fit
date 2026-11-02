# MediaPipe Models

The MediaPipe Pose Landmarker Full v1 model is stored here for local pose
detection, but the binary file is not committed to Git.

Expected default path:

```txt
backend/models/pose_landmarker_full.task
```

You can override this path with:

```txt
MEDIAPIPE_POSE_MODEL_PATH=/path/to/pose_landmarker.task
```

Download or verify the pinned model from the `backend` directory:

```bash
python scripts/download_mediapipe_model.py
```

The script uses a versioned official Google model URL and verifies SHA-256 before
atomically replacing the destination. Run it during deployment build. The
application runtime does not download models automatically.

Pinned SHA-256:

```txt
5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1
```

Full replaces the former Lite default after a same-image diagnostic exposed
incorrect near-leg knee localization with Lite. Both are official pretrained
MediaPipe models; no model is trained by this project. Full improves this retained
case, but is not a guarantee of anatomical accuracy for other riders or recordings.
IMAGE mode, three manually selected frames, angle definitions and starter ranges
are unchanged. See `work/bike-fit-diagnostics/03-fixes.md` for evidence and limits.
