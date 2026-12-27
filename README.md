# DeepTrace — AI-Powered Deepfake & Misinformation Detection System

Honeyshell Technology Solutions Pvt. Ltd.

A full-stack web application that analyses digital content and identifies potential deepfakes
and misinformation across five modules:

| Module | Verdicts | Model (open-source, CPU) |
|---|---|---|
| Image deepfake detection | REAL / FAKE + confidence | `dima806/deepfake_vs_real_image_detection` (ViT, CIFAKE) |
| Video deepfake detection | Aggregate REAL / FAKE over sampled frames | OpenCV sampling + image model above |
| AI-generated text detection | AI_GENERATED / HUMAN_WRITTEN | `openai-community/roberta-base-openai-detector` |
| Audio deepfake detection | REAL / FAKE | `mo-thecreator/Deepfake-audio-detection` |
| Misinformation / fact verification | SUPPORTED / CONTRADICTED / UNVERIFIED | `cross-encoder/nli-deberta-v3-small` + `sentence-transformers/all-MiniLM-L6-v2` |

No paid APIs, no API keys, no subscription AI services. All inference runs locally on CPU and
is tuned for a 16 GB RAM laptop.

## Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, react-router
- **Backend:** Python 3.10, FastAPI, SQLAlchemy 2, Alembic, JWT auth (python-jose), passlib/bcrypt
- **ML:** PyTorch, Transformers, sentence-transformers, scikit-learn, OpenCV, librosa, soundfile
- **Reports:** ReportLab (PDF)
- **Environment:** Conda (`deepfake-detection` env). No venv/virtualenv is used.

## Repository layout

```
backend/
  app/
    core/         config.py, security.py (JWT, bcrypt)
    db/           database.py (engine/session/Base)
    models/       SQLAlchemy models (User, Analysis, AnalysisEvidence, Report)
    schemas/      Pydantic request/response schemas
    api/routes/   auth.py, detection.py, analyses.py, admin.py, models.py
    ml/           model_manager.py + image/video/text/audio detectors + fact_checker.py
    services/     report_service.py (PDF generation)
  alembic/        migration environment + versions/0001_initial.py
  tests/          pytest suite (26 tests; ML layer mocked)
frontend/
  src/pages/      14 pages: Login, Register, Dashboard, 5 module pages, History,
                  Analysis detail, Reports, Profile, Settings, Admin
  src/components/ layout (sidebar/topbar), UI cards/states, shared detection widgets
  src/services/   axios client with JWT interceptor
  src/store/      auth context
scripts/setup_db.sh  PostgreSQL database bootstrap
uploads/  reports/  model_cache/   runtime artefacts (git-ignored)
```

## Installation (Ubuntu)

Prerequisites: conda (Miniconda/Anaconda), Node.js >= 18, PostgreSQL 16+ (optional — a
SQLite fallback is verified working).

### 1. Conda environment

```bash
cd multimodal-deepfake-detection
conda env create -f environment.yml     # creates env "deepfake-detection"
conda activate deepfake-detection
```

> `environment.yml` pins `bcrypt==4.0.1`. bcrypt 5.x breaks passlib 1.7.4 with
> "password cannot be longer than 72 bytes". If you already installed bcrypt 5, run
> `pip install bcrypt==4.0.1`.

### 2. Database

PostgreSQL (recommended):

```bash
sudo bash scripts/setup_db.sh
```

Then confirm `backend/.env` contains:

```
DATABASE_URL=postgresql://deepfake_user:deepfake_pass@localhost:5432/deepfake_db
```

No sudo access / quick local run — use the verified SQLite fallback:

```bash
cd backend
cp .env.example .env      # then set: DATABASE_URL=sqlite:///./deeptrace.db
```

Apply migrations (either database):

```bash
cd backend
conda activate deepfake-detection
alembic upgrade head
```

Note: the API also auto-creates tables at startup, so `alembic upgrade head` is for
explicit migration control.

### 3. Model downloads

Models download automatically from Hugging Face on first use and are cached under
`~/.cache/huggingface` (transformers) and `model_cache/` (sentence-transformers).
Approximate first-run downloads on a 16 GB machine:

- image ViT ~380 MB, audio classifier ~360 MB, RoBERTa detector ~500 MB,
  MiniLM embeddings ~90 MB, NLI DeBERTa ~180 MB

To pre-load everything once, run:

```bash
cd backend
conda run -n deepfake-detection python -c \
  "from app.ml.model_manager import get_model; [get_model(k) for k in ['image_deepfake','text_detector','audio_deepfake','nli','embeddings']]"
```

The Profile page also shows live per-model load status via `GET /api/models/status`.

## Running

Backend (port 8000):

```bash
cd backend
conda activate deepfake-detection
uvicorn app.main:app --reload --port 8000
# SQLite fallback instead:
DATABASE_URL=sqlite:///./deeptrace.db uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/api/docs

Frontend (port 5173, proxies /api to 8000):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173, register an account, and sign in. To get an
administrator account for the Admin Console:

```bash
cd backend
conda activate deepfake-detection
python - <<'PY'
from app.core.security import get_password_hash
from app.db.database import SessionLocal
from app.models.user import User
db = SessionLocal()
u = db.query(User).filter(User.email=="your@email.com").first()
u.is_admin = True; db.commit(); print("promoted", u.email)
PY
```

Production frontend build (verified: `tsc --noEmit && vite build` passes):

```bash
cd frontend && npm run build && npm run preview
```

## Testing

Backend (26 tests: auth, RBAC, detection endpoints, file validation, PDF report
round-trip, admin controls; ML layer is mocked so no model downloads occur):

```bash
cd backend
conda run -n deepfake-detection python -m pytest tests/ -v
```

Frontend build/type check:

```bash
cd frontend && npm run build
```

## API overview

All endpoints are prefixed with `/api`. Authenticated endpoints require
`Authorization: Bearer <JWT>`.

- `POST /auth/register` · `POST /auth/login` — return JWT + user
- `GET/PUT /auth/me`, `POST /auth/change-password`
- `POST /detect/image` (multipart `file`) — JPG/JPEG/PNG/WEBP ≤ 50 MB
- `POST /detect/video` (multipart `file`) — MP4/AVI/MOV/MKV/WEBM/FLV ≤ 200 MB
- `POST /detect/text` — multipart `text` or `file` (.txt/.md)
- `POST /detect/audio` (multipart `file`) — WAV/MP3/FLAC/OGG/M4A ≤ 50 MB
- `POST /detect/fact-check` — JSON `{"claim": "..."}`
- `GET /analyses`, `GET /analyses/dashboard`, `GET/DELETE /analyses/{id}`
- `POST /analyses/{id}/report`, `GET /analyses/{id}/reports`,
  `GET /analyses/{id}/report/{rid}/download` (PDF)
- `GET /models/status`
- Admin (JWT of an admin user): `GET /admin/users`, `GET /admin/stats`,
  `PATCH /admin/users/{id}/toggle-active`, `PATCH /admin/users/{id}/toggle-admin`
- `GET /health` (health), docs at `/api/docs`, `/api/redoc`

Every detection response stores and returns: verdict, confidence, model id,
processing time, module-specific details (frame table, audio metadata, AI/human
probabilities, evidence list) and an explicit limitations list.

## Report generation

From any completed analysis page press **Generate PDF Report**. Reports include
organisation branding, analysis ID/type, input details, verdict, confidence,
model information, evidence tables (fact-check module), timestamps, module
limitations, and a disclaimer. Files are stored under `reports/` and downloadable
from the Reports page.

## Architecture notes

- JWT bearer auth; bcrypt password hashing; per-user analysis isolation enforced
  in every query (users only see their own analyses, reports, dashboards).
- Admin RBAC (`is_admin`) guards `/api/admin/*`; the UI hides the console for
  non-admins and the router blocks it server-side.
- Model manager lazy-loads each model on first use, caches it, and isolates load
  failures per model so a broken model never crashes the API — endpoints return
  honest UNAVAILABLE/failed states with the captured error.
- Video module: OpenCV extracts up to 16 evenly spaced frames, optional Haar-cascade
  face detection, per-frame image-model inference, majority-vote aggregation.
- Fact module: keyword-normalised claim → Wikipedia REST search + DuckDuckGo HTML/lite
  scrape → MiniLM cosine-similarity ranking (threshold 0.25) → DeBERTa-v3-small NLI
  stance per evidence → conservative aggregation (SUPPORTED ≥ 50% entailment,
  CONTRADICTED ≥ 40% contradiction, otherwise UNVERIFIED).

## Known limitations

- Image model is trained on CIFAKE; expect reduced accuracy on GAN face swaps and
  out-of-distribution photography. No attention heatmaps exist for this checkpoint,
  so none are shown (never fabricated).
- Video verdicts are frame-sample majorities; localised manipulation can be missed,
  and audio tracks inside videos are not analysed.
- Text detector targets GPT-2-era generation; treat newer-LLM results as indicative.
  Inputs under 20 words return INSUFFICIENT_TEXT instead of a misleading verdict.
- Audio model generalises imperfectly across codecs/noise; clips < 1 s are unreliable.
  If the neural model cannot load, only acoustic features are returned and the result
  is UNAVAILABLE — no fabricated classification.
- Fact verification depends on live public endpoints (Wikipedia REST, DuckDuckGo).
  This network is currently rate-limited (HTTP 429) for full-sentence queries, so
  keyword-normalised queries are used; when retrieval fails the verdict is UNVERIFIED.
  Similarity scores are relatedness signals, never proof of truth.
- Inference is CPU-bound: first request per module includes model load (~10–60 s);
  subsequent requests are seconds.
- PostgreSQL could not be provisioned non-interactively during this build (no sudo);
  `scripts/setup_db.sh` performs it in one command, and the SQLite fallback was
  verified end-to-end (all modules, reports, RBAC).

## One-command startup and shutdown

From a single terminal:

```bash
./start.sh
```

The script does everything in order: puts the existing conda environment
`deepfake-detection` on `PATH` (no venv, no new environment), frees ports
8000/5432/5173 from stale listeners, checks PostgreSQL with `pg_isready`,
starts the backend (uvicorn, `backend/`, port 8000), waits until
`GET /api/health` responds, then starts the frontend dev server
(`frontend/`, port 5173). Both services keep running in that same terminal,
their logs streamed with `[backend]` / `[frontend]` prefixes, and full logs
are also written to `logs/backend.log` and `logs/frontend.log`.

Startup banner shows the URLs:

- Frontend UI: http://localhost:5173
- Backend API: http://127.0.0.1:8000 (docs at /api/docs)

Stopping: press `Ctrl+C` once in that terminal. Both the backend and the
frontend (including any uvicorn reloader and Vite child processes) are
terminated together; ports 8000 and 5173 are verified free afterwards. If
either service exits on its own, the script prints the failing service and
tails its log, then tears the other one down so nothing is left running.

Notes:

- The Vite dev server proxies `/api/*` to `http://127.0.0.1:8000`
  (`frontend/vite.config.ts`), so the browser talks only to port 5173 and the
  backend's CORS allowlist (`http://localhost:5173`, `http://127.0.0.1:5173`)
  also covers direct calls.
- `./start.sh` keeps the existing `backend/.env` and PostgreSQL configuration
  untouched; it never creates or activates any new Python environment.
- Two-terminal manual startup (backend uvicorn + frontend `npm run dev`) still
  works exactly as documented in the "Running" section above.
