# Single-service Covaric: build the React (Vite) UI, then serve it from FastAPI
# at the same origin as the API. One container, one URL, no CORS. Used by
# render.yaml. Mirrors the ReserveFlow deployment pattern.

# ---- Stage 1: build the UI ----
FROM node:20-alpine AS ui
WORKDIR /ui
COPY ui/package.json ui/package-lock.json* ./
RUN npm install
COPY ui/ ./
# Empty API URL -> the client makes same-origin relative requests.
ENV VITE_API_URL=""
RUN npm run build

# ---- Stage 2: API + bundled UI ----
FROM python:3.12-slim
WORKDIR /app

# Install the covaric package (engine + API extra) from source.
COPY pyproject.toml README.md ./
COPY covaric ./covaric
RUN pip install --no-cache-dir ".[api]"

# Bundle the built UI and point FastAPI at it.
COPY --from=ui /ui/dist ./ui_dist
ENV COVARIC_STATIC_DIR=/app/ui_dist

# Projects/models persistence: SQLite on the Render persistent disk mounted at
# /data (see render.yaml). Survives redeploys.
ENV COVARIC_DB_PATH=/data/covaric.db

EXPOSE 8000

# Honor $PORT when a host (e.g. Render) injects it; default to 8000 locally.
CMD ["sh", "-c", "uvicorn covaric.api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
