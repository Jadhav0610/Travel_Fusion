# Travel Fusion

AI-powered travel planning platform for India — CNN-based landmark recognition, a RAG travel
assistant (FAISS + Gemini), AI-generated itineraries, hotel & attraction recommendations,
navigation, weather, and budget planning.

Built across three phases:

- **Prompt 1** — architecture, database design, and dataset preparation (done).
- **Prompt 2** — full-stack implementation: backend, frontend, all business-logic modules (done).
- **Prompt 3** — landmark recognition model training, Gemini + FAISS RAG assistant, Docker (done — this document).

## Project structure

```
Travel-Fusion/
├── backend/          FastAPI + MongoDB (Beanie ODM) — clean architecture
│   ├── app/
│   │   ├── routes/          thin route definitions
│   │   ├── controllers/     request/response shaping
│   │   ├── services/        business logic (incl. prediction_service, assistant_service)
│   │   ├── repositories/    MongoDB data access
│   │   ├── models/          Beanie documents (15 collections)
│   │   ├── schemas/         Pydantic request/response schemas
│   │   ├── authentication/  JWT + password hashing
│   │   ├── middleware/      error handling, logging, rate limiting
│   │   ├── configuration/   env-based settings
│   │   └── database/        Mongo connection + Beanie init
│   ├── scripts/        seed scripts + seed data
│   └── Dockerfile
├── frontend/          React + Vite + TypeScript + Tailwind v4 + ShadCN-style UI
│   ├── src/
│   │   ├── pages/      one folder per feature (auth, dashboard, landmarks, trips, budget, hotels, tourism, navigation, assistant, profile)
│   │   ├── components/ ui/ (ShadCN-pattern primitives) + layout/ (Navbar, Footer)
│   │   ├── services/    one API client wrapper per backend module
│   │   ├── contexts/    Auth + Theme
│   │   └── routes/      ProtectedRoute
│   ├── Dockerfile
│   └── nginx.conf
├── ai/
│   ├── data_prep/       dataset validation, dedup, stratified split (prepare_dataset.py)
│   ├── training/         transfer-learning pipeline (train.py, models.py, dataset.py, evaluate_and_select.py)
│   ├── inference/        LandmarkPredictor — loads the exported champion model (predictor.py)
│   ├── rag/               knowledge-base builder + FAISS retriever (build_knowledge_base.py, retriever.py, curated_travel_guidelines.md)
│   ├── saved_models/      per-arch checkpoints + the exported champion/ (TorchScript, gitignored)
│   └── embeddings/        FAISS index + chunk metadata (gitignored, rebuild via build_knowledge_base.py)
├── datasets/              landmarks, temples, hotels, tourism, budget cost-reference (see below)
├── tests/backend/         pytest suite (37 tests, run against an in-memory Mongo — no real DB needed)
├── docker-compose.yml     mongo + backend + frontend (nginx), for containerized deployment
└── pytest.ini
```

## Datasets

| Path | Source | Notes |
|---|---|---|
| `datasets/landmarks/india_landmarks_v4/` | Roboflow | 24-class CNN training set — the sole training source (see "AI landmark recognition" below for why) |
| `datasets/landmarks/india_landmarks_v1_legacy/` | Roboflow | superseded by v4, kept as backup, not used in training |
| `datasets/temples/indian_temples/` | Kaggle | 10 named temples, separate from the trained landmark classes, not used in training |
| `datasets/hotels/hotel_bookings.csv` | Kaggle "Hotel Booking Demand" | European booking-behavior data — used for aggregate analytics (`/hotels/demand-insights`), **not** literal hotel listings |
| `datasets/tourism/destinations.csv` | Kaggle | 1000 rows but only **5 unique** destinations (duplicated with randomized popularity noise) — deduplicated wherever used |
| `datasets/tourism/kerala_karnataka_districts_tourism.csv` | Kaggle | 720 real named places, used as-is |
| `datasets/tourism/tourism_dataset.csv`, `reviews.csv`, `users.csv`, `user_history.csv` | Kaggle | anonymized/synthetic placeholder data (garbled location names, demo users) — **not used anywhere**, real-data-only policy |
| `datasets/budget/travel_cost_reference.csv` | hand-built | approximate per-city, per-tier daily costs — a planning estimate, not live pricing |

## AI landmark recognition (Phase 18-21)

**Model**: EfficientNetB0, transfer-learned from ImageNet weights (frozen backbone for 6 epochs,
then full fine-tuning), selected over MobileNetV2 after head-to-head evaluation:

| Model | Test accuracy | Top-5 accuracy | F1 (macro) | Params size | Inference speed |
|---|---|---|---|---|---|
| **EfficientNetB0 (champion)** | **96.3%** | 98.9% | 96.9% | 15.7 MB | ~2.0 ms/image (GPU) |
| MobileNetV2 | 95.1% | 98.7% | 95.0% | 8.8 MB | ~1.6 ms/image (GPU) |

Trained on an RTX 3050 (CUDA) in ~10 minutes total for both models combined. Full metrics,
confusion matrices, and the comparison report are in `ai/evaluation/`.

**Why only `india_landmarks_v4`, not a merge of all landmark datasets**: the app's `landmarks`
MongoDB collection is seeded with 24 richly-detailed records (history, architecture, visitor
info, FAQs) whose `class_label` values exactly match this dataset's 24 classes. Training on
additional classes from the legacy/temple datasets would let the model predict landmarks the
app has no knowledge-base entry for — breaking the predict → auto-retrieve-info flow this
feature is built around.

**Pipeline**: `ai/data_prep/prepare_dataset.py` (corruption/dedup check via hash+PIL verify,
stratified 70/15/15 split — pools all of Roboflow's train/valid/test folders first since the
provided split is missing 2-3 classes from valid/test) → `ai/training/train.py` (per-arch,
WeightedRandomSampler for the 23-to-310-images-per-class imbalance, mixed precision, TensorBoard,
early stopping, auto-resume) → `ai/training/evaluate_and_select.py` (full metrics on the held-out
test set, picks the champion, exports TorchScript) → `ai/inference/predictor.py` (loads the
TorchScript model once at first use; the `/predictions/recognize` endpoint calls it, then
auto-hydrates full landmark info via the existing `LandmarkService.get_by_class_label`).

To retrain from scratch:
```bash
python ai/data_prep/prepare_dataset.py
python ai/training/train.py --arch efficientnet_b0 --epochs 30 --freeze-epochs 6
python ai/training/train.py --arch mobilenet_v2 --epochs 30 --freeze-epochs 6
python ai/training/evaluate_and_select.py   # picks the winner, exports ai/saved_models/champion/
```

## RAG travel assistant (Phase 23-24)

FAISS (`IndexFlatIP`, cosine similarity via normalized vectors) over 910 text chunks embedded
with `all-MiniLM-L6-v2` (Sentence-Transformers), built from real project data only:

- The 24 seeded landmark records (history, architecture, visitor info, tips, FAQs)
- The 5 real destinations + 692 real district-level places from the tourism datasets
- The per-city budget reference (20 cities × 3 tiers)
- `ai/rag/curated_travel_guidelines.md` — hand-authored general guidance (safety, culture,
  packing, language, money, food) for topics no dataset actually covers

Deliberately excluded: `tourism_dataset.csv` and the synthetic reviews/users/history CSVs (see
Datasets table above) — never fed into anything presented to the user as real information.

At chat time, `AssistantService` retrieves the top-5 chunks for the user's message, injects them
as grounding context into a system-prompted Gemini call (`gemini-2.5-flash` by default, via
`google-genai`), and persists the conversation to the `chat_history` collection so follow-ups
have memory. The system prompt explicitly instructs the model not to invent specifics beyond the
retrieved context.

To rebuild the index after changing any source data:
```bash
python ai/rag/build_knowledge_base.py
```

## Backend setup

```bash
cd backend
python -m venv .venv
./.venv/Scripts/activate        # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt   # includes CPU torch/torchvision, faiss-cpu, sentence-transformers, google-genai
cp .env.example .env              # fill in MONGO_URI at minimum
```

Set `GEMINI_API_KEY` in `.env` to enable the assistant (get one at
https://aistudio.google.com/apikey) — without it, `/assistant/chat` returns a clear 502 rather
than failing silently. `OPENWEATHER_API_KEY` / `OPENROUTESERVICE_API_KEY` are likewise optional
and fail the same way.

Start MongoDB (locally, via Docker, or Atlas), then seed the reference data and build the AI
artifacts:

```bash
python scripts/seed_landmarks.py        # 24 landmarks with full history/visitor info
python scripts/seed_tourist_places.py   # 724 tourist places
python ../ai/data_prep/prepare_dataset.py
python ../ai/training/train.py --arch efficientnet_b0 --epochs 30 --freeze-epochs 6
python ../ai/training/train.py --arch mobilenet_v2 --epochs 30 --freeze-epochs 6
python ../ai/training/evaluate_and_select.py
python ../ai/rag/build_knowledge_base.py
```

Run the API:
```bash
uvicorn app.main:app --reload --port 8000
```

Swagger docs: `http://localhost:8000/api/docs`

## Frontend setup

```bash
cd frontend
npm install
cp .env.example .env    # VITE_API_BASE_URL defaults to /api/v1, proxied to localhost:8000 in dev
npm run dev
```

## Running with Docker

```bash
cp backend/.env.example backend/.env   # fill in GEMINI_API_KEY etc.
docker compose build                    # backend image needs ai/saved_models/champion + ai/embeddings to already exist locally
docker compose up
```

Frontend on `http://localhost` (nginx, reverse-proxies `/api` and `/uploads` to the backend
container), backend on `http://localhost:8000`, MongoDB persisted to a named volume and also
exposed on `localhost:27018` (non-default host port, so it won't collide with a MongoDB you
already have running locally). The backend image bakes in whatever's currently in
`ai/saved_models/champion/` and `ai/embeddings/` at build time — train the model and build the
RAG index locally first (see above).

Seed scripts read `datasets/*.csv` directly and that folder isn't baked into the (already
2.6GB) backend image on purpose — run them from the host against the exposed Mongo port instead
of `docker exec`:
```bash
cd backend && MONGO_URI=mongodb://localhost:27018 ./.venv/Scripts/python.exe scripts/seed_landmarks.py
cd backend && MONGO_URI=mongodb://localhost:27018 ./.venv/Scripts/python.exe scripts/seed_tourist_places.py
```

## Running tests

```bash
pip install -r backend/requirements-dev.txt   # from repo root
pytest                                         # runs tests/backend against an in-memory Mongo, no real DB needed
```

37 tests: auth, landmarks, trips, budget, reviews/favorites, **landmark recognition** (runs
real inference through the trained model against a held-out test image), and **the RAG
assistant** (mocks the Gemini call but exercises the real FAISS retrieval and session
persistence).

## What's implemented

**Backend** — Auth (register/OTP verify/login/refresh/forgot-reset/change password, JWT,
rate-limited), Users/Profile, Landmarks (full info pages, seeded with real content for all 24
trained classes), **AI landmark recognition** (EfficientNetB0, 96.3% test accuracy, auto-hydrates
full landmark info on a confident prediction), Tourism recommendations (personalized + hidden
gems, seeded with 724 real places), Hotels (recommendation engine + real Kaggle-dataset booking
analytics), Trip Planner (structured + natural-language input, real itinerary generation, PDF
export), Budget Planner (per-city/tier cost estimation, auto-alerts on overspend, PDF export),
Reviews (rate/like/report with auto-hide), Favorites, Notifications, Weather (OpenWeatherMap),
Navigation (OpenRouteService routing + no-key OSM POI search), **RAG travel assistant**
(FAISS + Gemini, conversation memory).

**Frontend** — Landing page, full auth flow, Dashboard, Landmarks (browse/search/detail with
reviews and favoriting), **AI landmark-recognition upload page** (drag-and-drop → real inference
→ top-5 predictions → jump to the matched landmark's detail page), Trip Planner (guided form +
free-text), Budget Planner (live pie-chart breakdown), Hotels, Tourism (browse/hidden-gems/
personalized tabs), Navigation (Leaflet map with click-to-route and nearby-POI search), **AI
Assistant** (markdown-rendered chat, session persistence, suggested prompts, source chips per
reply), Profile. Dark mode, responsive layout, Framer Motion micro-animations throughout.

**Honestly incomplete / left for further work**: hotel *inventory* (the underlying dataset has
no real hotel listings, so this stays analytics-only rather than fabricated); CI/CD pipeline;
managed cloud deployment (Vercel/Render/Atlas) — the app is deployment-ready via
`docker-compose.yml` but hasn't been pushed to a live managed environment.
