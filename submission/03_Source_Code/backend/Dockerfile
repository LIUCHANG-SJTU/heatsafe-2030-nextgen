FROM python:3.11-slim

WORKDIR /workspace/backend
COPY backend/pyproject.toml .
COPY backend/app ./app
RUN pip install --no-cache-dir '.[m1,m2,m3b]'
COPY data /workspace/data
ENV FIXTURE_GRID_PATH=/workspace/data/processed/fixture_grids.json
ENV PROVENANCE_PATH=/workspace/data/provenance/fixture_grids.metadata.json
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
