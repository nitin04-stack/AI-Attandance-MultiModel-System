# Build React frontend
FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package*.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


# Python backend
FROM python:3.13-slim-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    libportaudio2 \
    libsndfile1 \
    ffmpeg \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY . .

RUN uv sync --locked --no-dev

COPY --from=frontend-build \
    /app/frontend/dist \
    /app/frontend/dist

RUN mkdir -p models student_db

RUN curl -fL --retry 3 \
    https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite \
    -o models/blaze_face_short_range.tflite

RUN curl -fL --retry 3 \
    https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task \
    -o models/face_landmarker.task

EXPOSE 10000

CMD ["sh", "-c", "uv run --no-sync python -m uvicorn backend.web_app:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]