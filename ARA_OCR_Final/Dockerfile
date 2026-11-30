# Stage 1: Build React Frontend
FROM node:20-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Production Python Backend + Static SPA
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements-render.txt ./backend/requirements-render.txt
RUN pip install --no-cache-dir -r backend/requirements-render.txt
COPY backend/ ./backend/
COPY data/ ./data/
COPY models/ ./models/
COPY training_report.json ./training_report.json
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist
WORKDIR /app/backend
ENV USE_GPU=false
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
