# MediaPipe Models

Place the MediaPipe Pose Landmarker model file here for local pose detection.

Expected default path:

```txt
backend/models/pose_landmarker_lite.task
```

You can override this path with:

```txt
MEDIAPIPE_POSE_MODEL_PATH=/path/to/pose_landmarker.task
```

The service does not download models automatically. Keep model setup explicit and deterministic.
