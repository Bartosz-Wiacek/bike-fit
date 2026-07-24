# MediaPipe Models

The MediaPipe Pose Landmarker Lite v1 model is stored here for local pose
detection, but the binary file is not committed to Git.

Expected default path:

```txt
backend/models/pose_landmarker_lite.task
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
