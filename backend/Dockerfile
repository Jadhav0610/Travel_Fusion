# Build context is the repo root (see docker-compose.yml) so this image can also COPY ai/ —
# the backend imports ai/inference/predictor.py and ai/rag/retriever.py at request time for
# landmark recognition and the RAG assistant.
FROM python:3.11-slim

WORKDIR /srv

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app ./backend/app
COPY backend/scripts ./backend/scripts

# Trained model + RAG index — build these locally first (ai/training/*, ai/rag/build_knowledge_base.py)
# before building this image; they are not regenerated at build time.
COPY ai/inference ./ai/inference
COPY ai/rag ./ai/rag
COPY ai/saved_models/champion ./ai/saved_models/champion
COPY ai/embeddings ./ai/embeddings

# budget_calculator_service.py and hotel_analytics_service.py read these two CSVs directly at
# request time (not just at seed time), so — unlike the rest of datasets/, which is excluded via
# .dockerignore to keep this image small — they must be baked in.
COPY datasets/budget/travel_cost_reference.csv ./datasets/budget/travel_cost_reference.csv
COPY datasets/hotels/hotel_bookings.csv ./datasets/hotels/hotel_bookings.csv

WORKDIR /srv/backend
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
