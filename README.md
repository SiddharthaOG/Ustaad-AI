# Ustaad AI

A voice-first diagnostic co-pilot and billing handoff console for Indian mechanics and field technicians. It accepts Hindi, Hinglish, and English audio with optional JPEG equipment photos, then turns spoken fault descriptions into grounded diagnosis guidance and technician-reviewed bill drafts.

[Live API](https://ustaad-ai-api.onrender.com) · [Repository](https://github.com/SiddharthaOG/Ustaad-AI) · [API Reference](docs/API_REFERENCE.md) · [Audio Pipeline](docs/AUDIO_PIPELINE.md) · [Local Development](docs/LOCAL_DEVELOPMENT.md) · [Workshop Console](docs/WORKSHOP_CONSOLE.md)

## Architecture & Engineering Decisions

### 1. Model interpretation is separated from authoritative validation

Gemini handles transcription and candidate extraction. It does not determine fault-code meanings, citations, safety policy, or bill totals. The FastAPI backend matches candidates against a verified, manufacturer-scoped knowledge base, applies deterministic safety rules, and returns structured diagnosis guidance with source references and optional text-to-speech output.

### 2. Technician-reviewed billing with server-side Decimal arithmetic

Billing is split into transcription (`POST /api/bill/transcribe`), candidate extraction (`POST /api/bill/extract`), technician review, and confirmation (`POST /api/bill/confirm`). The backend recalculates line totals and the final amount using Python `Decimal`; the browser generates a customer-copy PDF only from a complete confirmed response. The combined `POST /api/bill` route remains available for the single-request extraction flow.

### 3. In-memory media processing

Audio and optional JPEG uploads are validated and processed in memory. The backend does not persist the uploaded media, and the MVP has no user accounts or database-backed bill history. Browser audio previews and local bill drafts are handled separately from backend storage.

### 4. Contract-driven API and focused verification scripts

The API exposes health, diagnosis, text-to-speech, and billing endpoints documented in [docs/API_REFERENCE.md](docs/API_REFERENCE.md) and the running FastAPI OpenAPI page at `/docs`. Frontend checks are split into scripts for audio capture, media validation, diagnosis, billing, API behaviour, TTS, and the Workshop Console.

## Tech Stack

| Layer | Technology | Version | Responsibility |
|---|---|---|---|
| Frontend | Next.js, React, React DOM | 16.4.6, 19.3.0, 19.3.0 | Voice-first diagnosis and billing UI |
| Language / Styling | TypeScript, Tailwind CSS | ^5, 4.3.3 | Type safety and styling |
| Backend | FastAPI, Uvicorn, Pydantic | 0.165.0, 0.54.0, 2.14.4 | API routing, validation and deterministic rules |
| Media / AI | python-multipart, Pillow, google-genai | 0.0.34, 12.3.0, 2.34.0 | In-memory upload validation and Gemini integration |
| Testing | pytest, httpx, ESLint, Node scripts | 9.2.0, 0.29.0, ^9 | Backend API tests, frontend checks and linting |
| Deployment | Vercel, Render, Docker Compose | Python 3.11 | Frontend, API service and local multi-service setup |

## Local Development

### Prerequisites

- Python 3.11
- Node.js 20 or newer and npm
- Gemini API key for live AI-backed requests
- Docker Compose (optional)

### 1. Configure and start the backend

From the repository root:

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements-dev.txt
Copy-Item backend/.env.example backend/.env
# Set GEMINI_API_KEY in backend/.env.
uvicorn app.main:app --app-dir backend --env-file backend/.env --reload --host 127.0.0.1 --port 8000
~~~

The API is available at http://127.0.0.1:8000, with interactive documentation at http://127.0.0.1:8000/docs.

### 2. Start the frontend

In a second terminal:

~~~powershell
cd frontend
npm ci
# Optional: create .env.local with NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000.
npm run dev
~~~

Open http://localhost:3000. Both services can also be started with the root `docker-compose.yml`.

## Testing

Frontend, from `frontend/`:

~~~bash
npm test
npm run lint
npx tsc --noEmit
npm run build
~~~

The `npm test` script runs the audio, media-validation, diagnosis, billing, API-client, TTS, and Workshop Console checks.

Backend, from the repository root:

~~~bash
python -m compileall -q backend/app backend/tests
python -m pytest -q backend/tests
~~~

Backend tests use mocked provider responses; they validate application behaviour without requiring a live Gemini request.

## Benchmarks & Engineering Impact

The repository does not yet contain a fixed, human-labelled accuracy benchmark. These measurements should be established with a consistent audio/transcript fixture set before reporting quality improvements.

| Metric | Baseline | Current | Measurement |
|---|---|---|---|
| Grounded fault-code identification accuracy | Not benchmarked | Not benchmarked | Fixed Hindi, Hinglish, and English audio corpus with known equipment and codes |
| Diagnosis extraction accuracy and source correctness | Not benchmarked | Not benchmarked | Score extracted fields and knowledge-base source matches against labelled transcripts |
| Deterministic safety-rule coverage | Not benchmarked | Not benchmarked | Measure exact coverage against the safety test matrix |
| Parts and labour extraction accuracy | Not benchmarked | Not benchmarked | Compare candidate line items with human-annotated transcripts |
| Bill calculation correctness | Not benchmarked | Not benchmarked | Verify quantity rounding, missing-price handling, and Decimal totals independently of model extraction |

## Project Structure

| Path | Purpose |
|---|---|
| `frontend/src/` | Next.js App Router UI and voice/billing components |
| `frontend/scripts/` | Node verification scripts invoked by `npm test` |
| `backend/app/` | FastAPI routes, knowledge-base matching, safety rules, Gemini client and Decimal billing |
| `backend/data/` | Manufacturer-scoped knowledge-base data |
| `backend/tests/` | Backend test suite |
| `docs/` | API, audio pipeline, setup, demo and workshop documentation |
| `docs/source-pack/` | Original brief, pitch deck and reference test fixtures |
| `docker-compose.yml` | Local multi-service setup |

## Product Boundaries

Workshop stories use fictional demo fixtures. The MVP does not provide payment processing, WhatsApp delivery, persistent bill history, user accounts, or GST invoicing. Customer-copy PDFs are generated locally after backend confirmation.

