# Local Development Guide

This guide explains how to run Ustaad AI locally on Windows, macOS or Linux. The PowerShell examples are written for Windows; equivalent shell commands are included where useful.

## 1. Project overview

Ustaad AI has two applications:

- `frontend/`: Next.js App Router application (React + TypeScript).
- `backend/`: FastAPI application (Python + Pydantic).

The browser calls the backend directly. The backend uses Gemini for interpretation and speech generation; deterministic backend logic controls diagnosis grounding, safety rules and bill arithmetic.

## 2. Prerequisites

Install:

- Git
- Node.js 20 or newer and npm
- Python 3.11 or newer
- A Google Gemini API key for live AI-backed diagnosis, billing extraction and TTS

Optional: Docker Desktop / Docker Engine with Docker Compose.

Check versions:

```powershell
git --version
node --version
npm --version
py --version
```

## 3. Get the repository

```powershell
git clone https://github.com/SiddharthaOG/Ustaad-AI.git
Set-Location Ustaad-AI
```

If you already have the repository, update your local main branch:

```powershell
git switch main
git pull --ff-only origin main
```

## 4. Configure the backend

From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements-dev.txt
Copy-Item backend\.env.example backend\.env
```

Open `backend/.env` and set:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
```

Keep the real key private. Never commit `backend/.env`, paste it into an issue, or place it in a `NEXT_PUBLIC_*` variable. The repository ignores environment files.

The remaining values in `backend/.env.example` are optional defaults. The most relevant settings are:

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Credentials for live Gemini requests |
| `GEMINI_MODEL` | Structured interpretation model |
| `GEMINI_TIMEOUT_SECONDS` | Bounded provider request timeout |
| `GEMINI_TTS_MODEL` | Speech-generation model |
| `GEMINI_TTS_VOICE` | Prebuilt TTS voice |
| `SAFETY_STRINGS_APPROVED` | Enables draft localized safety strings only after explicit human review |
| `CORS_ORIGINS` | Comma-separated browser origins allowed to call the API |
| `SERVICE_VERSION` | Version string returned by health |

Do not set `SAFETY_STRINGS_APPROVED=true` unless the localized safety strings have actually been reviewed and approved.

## 5. Start the backend

Run from the repository root with the virtual environment activated:

```powershell
uvicorn app.main:app --app-dir backend --env-file backend/.env --reload --host 127.0.0.1 --port 8000
```

Expected local URLs:

- API: http://127.0.0.1:8000
- Health: http://127.0.0.1:8000/health
- Interactive OpenAPI docs: http://127.0.0.1:8000/docs

Check health in a second terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The response should contain `status: ok` and `service: ustaad-ai-api`.

## 6. Start the frontend

Open a second terminal:

```powershell
Set-Location frontend
npm ci
```

Create `frontend/.env.local` if you need to override the API URL:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

Start Next.js:

```powershell
npm run dev
```

Open http://localhost:3000.

The API client defaults to `http://localhost:8000` if `NEXT_PUBLIC_API_BASE_URL` is not set. Restart the frontend dev server after changing environment variables.

## 7. Run both services with Docker Compose

Docker is an alternative to the native setup above. From the repository root:

1. Create `backend/.env` from `backend/.env.example` and add the Gemini key.
2. Run:

```bash
docker compose up --build
```

Open:

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

Useful commands:

```bash
docker compose ps
docker compose logs -f backend frontend
docker compose down
```

Compose waits for the backend health check before starting the frontend. The frontend image receives `NEXT_PUBLIC_API_BASE_URL` at build time; set it before building if the browser must call a different backend host.

## 8. Run tests and quality checks

### Frontend

Run from `frontend/`:

```bash
npm test
npm run lint
npx tsc --noEmit
npm run build
```

The test script runs the audio, media validation, diagnosis, billing, API client, TTS and Workshop Console checks.

### Backend

Run from the repository root with the virtual environment active:

```bash
python -m compileall -q backend/app backend/tests
python -m pytest -q backend/tests
```

Backend tests use mocked provider responses; they do not require a live Gemini key. A successful test suite does not, by itself, prove live provider connectivity.

## 9. CORS when using another frontend origin

The backend allows only origins configured through `CORS_ORIGINS` plus explicitly listed development/preview origins in the application. An origin is the scheme + host + optional port; it must not contain a path.

Example:

```dotenv
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,https://your-preview.example
```

When testing a new preview:

1. Copy the exact origin shown in the browser address bar (omit paths such as `/workspace`).
2. Add it to the backend's comma-separated `CORS_ORIGINS`.
3. Restart the backend.
4. Retry the browser request.

For production, configure the exact production Vercel origin in Render's environment settings. Do not use `*` as a workaround. See [Troubleshooting](./TROUBLESHOOTING.md#cors-errors).

## 10. Security and data handling

- Never commit real API keys or environment files.
- Do not log audio, image bytes, customer transcripts, provider payloads or credentials.
- Audio and image uploads are validated and processed in memory; do not add persistence without an explicit product/security decision.
- Use fictional sample details when recording or sharing demos.
- Do not represent demo PDFs as invoices, proof of payment or tax documents.

## 11. Before opening a pull request

```bash
# Frontend
cd frontend
npm test
npm run lint
npx tsc --noEmit
npm run build

# Backend (from repository root)
python -m compileall -q backend/app backend/tests
python -m pytest -q backend/tests
```

Then check:

```bash
git diff --check
git status --short
```

See [Contributing](../CONTRIBUTING.md) for branch and pull-request expectations.
