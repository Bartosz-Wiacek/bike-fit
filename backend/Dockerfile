FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENCV_FFMPEG_THREADS=1
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg libgl1 libglib2.0-0 libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY scripts/download_mediapipe_model.py scripts/
RUN python scripts/download_mediapipe_model.py
RUN apt-get update && apt-get install -y --no-install-recommends libgles2 libegl1 \
    && rm -rf /var/lib/apt/lists/*
COPY app/ app/

RUN useradd --create-home bikefit && mkdir data uploads && chown bikefit data uploads
USER bikefit
ENV STORAGE_PROVIDER=s3
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-access-log"]
