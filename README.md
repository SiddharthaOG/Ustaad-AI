<div align="center">

# Ustaad AI

**A voice-first diagnostic co-pilot for India's mechanics and field technicians.**

Speak the problem. Understand the machine. Make the next decision with confidence.

[![Next.js](https://img.shields.io/badge/Next.js-16-000000?style=flat-square&logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-149ECA?style=flat-square&logo=react)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Gemini](https://img.shields.io/badge/AI-Gemini-8E75B2?style=flat-square&logo=googlegemini)](https://ai.google.dev/)
[![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?style=flat-square&logo=vercel)](https://vercel.com/)
[![Render](https://img.shields.io/badge/Backend-Render-46E3B7?style=flat-square&logo=render)](https://render.com/)

[**Open Ustaad AI**](https://ustaad-ai-dun.vercel.app/) · [Workspace](https://ustaad-ai-dun.vercel.app/workspace) · [Source code](https://github.com/SiddharthaOG/Ustaad-AI) · [API health](https://ustaad-ai-api.onrender.com/health)

</div>

---

## The problem

A technician often starts a job with incomplete information: a customer describes a symptom, the technician has to interpret it, and the customer needs to understand what happens next. That process can involve repeated questions, uncertain fault-code lookups and manual paperwork.

Ustaad AI is designed around a more natural workflow: describe the problem in your own words, optionally show the equipment, and receive a structured response that makes evidence and uncertainty visible.

## What Ustaad AI does

### Voice-first diagnosis

- Record or upload a supported audio clip in Hindi, Hinglish or English.
- Optionally attach an equipment photo.
- Review the transcript and structured diagnosis.
- See whether a fault-code match is grounded in the verified knowledge base.
- Inspect the source behind a grounded match.
- Receive safety guidance before repair/check steps.
- Listen to a generated spoken summary where supported.

### Billing handoff

- Transcribe a spoken job summary.
- Extract candidate parts and labour into an editable draft.
- Review ambiguous mentions and missing prices.
- Confirm the bill through the backend's authoritative Decimal calculation.
- Generate a customer-copy PDF only after complete confirmation.

The PDF is generated in the browser from the backend-confirmed response. Ustaad does not send WhatsApp messages, record payments, persist bills or issue GST invoices.

### Guided workshop stories

The workspace includes three prepared stories to demonstrate different technician situations:

| Scenario | What it demonstrates |
|---|---|
| **Rajesh — air conditioner** | Equipment identification, code extraction, manufacturer-scoped knowledge lookup and source display |
| **Amit — unsafe DIY attempt** | Uncertainty handling, safety-first guidance and escalation rather than risky instructions |
| **Imran — commercial refrigerator** | Equipment-specific intake, food-safety considerations and responsible escalation when the knowledge base cannot support a fault claim |

These scenarios use fictional customer details and clearly labelled demo fixtures. They are guided demonstrations, not real service records. Demo billing items still pass through backend confirmation, and their PDFs are marked **DEMO ONLY**.

## Product principles

1. **Ground facts, don't invent them.** A fault meaning or source is shown as verified only when it matches an approved knowledge-base entry.
2. **Safety before troubleshooting.** Deterministic safety guidance takes priority over repair instructions.
3. **Make uncertainty visible.** Ambiguous, unsupported or unverified results should ask for confirmation or remain explicitly ungrounded.
4. **Keep the human in control.** Technicians review findings and bill details before acting or sharing.
5. **Treat media carefully.** Audio and image uploads are validated and processed in memory; the backend is not designed to persist them.

## Architecture

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js App Router, React, TypeScript | Recording, media review, diagnosis UI, guided stories, billing review and customer-copy PDF |
| Backend | Python, FastAPI, Pydantic | Media validation, diagnosis orchestration, deterministic safety, bill extraction and Decimal confirmation |
| AI services | Google Gemini | Speech/content interpretation and text-to-speech generation |
| Knowledge | Verified, manufacturer-scoped entries | Grounding fault-code meanings and source references |
| Hosting | Vercel + Render | Frontend and API deployment |

</div>

### Request flow

```text
Technician
    |
    v
Next.js workspace
    |  audio + optional JPEG
    v
FastAPI backend
    |
    +--> Validate media
    |
    +--> Gemini interpretation
    |
    +--> Validate extracted candidate
    |
    +--> Match verified knowledge base
    |
    +--> Apply deterministic safety rules
    |
    v
Structured diagnosis + source + safety guidance
    |
    v
Frontend review and optional spoken summary

Billing path:
Frontend WAV capture -> backend transcription -> editable transcript
  -> structured candidate extraction -> technician line/mention review
  -> backend Decimal confirmation -> customer-copy PDF (print-to-save)
```

The model interprets the input; it is not the authority for fault-code facts, citations, safety policy or bill arithmetic. The backend and application logic enforce those boundaries.

---

## Repository layout

```text
Ustaad-AI/
├── frontend/                 # Next.js application
│   ├── src/app/              # Landing page and workspace
│   ├── src/lib/api/          # API client, contracts and demo fixtures
│   └── scripts/              # Frontend regression tests
├── backend/                  # FastAPI service
│   ├── app/                  # API, validation and diagnosis logic
│   ├── data/                 # Knowledge and safety datasets
│   └── tests/                # Backend tests
├── source-pack/              # Reference material and source datasets
├── docs/                     # Project and audit documentation
└── Ustaad_AI_Dual_Execution_Plan.md
```

---

## Run with Docker Compose

The recommended quick start runs the Next.js frontend and FastAPI backend together.

### Prerequisites

- Docker Desktop (Windows/macOS) or Docker Engine with the Docker Compose plugin
- A Gemini API key for live diagnosis and TTS (the demo UI can start without one)

### 1. Configure the backend

```bash
cp backend/.env.example backend/.env
```

Add your `GEMINI_API_KEY` to `backend/.env`. Keep this file private; it is excluded from the Docker build context and Git.

### 2. Build and start both services

```bash
docker compose up --build
```

Open the application at [http://localhost:3000](http://localhost:3000). The backend is available at [http://localhost:8000](http://localhost:8000), with interactive API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

Compose waits for the backend health check before starting the frontend. The browser-facing API URL defaults to `http://localhost:8000`; if you change the host or port, set `NEXT_PUBLIC_API_BASE_URL` before rebuilding the frontend image.

Useful commands:

```bash
docker compose ps
docker compose logs -f backend frontend
docker compose down
```

### Run without Docker

If you prefer a native development environment, see [backend setup](./backend/README.md) and install the frontend dependencies with `npm ci` inside `frontend/`. Set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in `frontend/.env.local` when needed.

---

## Tests

Run frontend checks from `frontend/`:

```bash
npm test
npm run lint
npx tsc --noEmit
npm run build
```

Run backend tests from the repository root:

```bash
python -m compileall -q backend\app backend\tests
python -m pytest -q backend\tests
```

---

## Current scope and limitations

- Live diagnosis and TTS use the connected backend service.
- Diagnosis grounding is limited to entries that pass the backend's verification rules. Unsupported equipment or codes must remain ungrounded.
- Hindi/Hinglish speech quality can vary by model and input; generated audio should be reviewed before relying on it.
- The three workshop narratives contain fictional customers and scenario data for demonstration.
- The live billing backend is integrated. Prepared workshop roleplays use clearly labelled illustrative items but send them through real backend confirmation; their PDFs are marked DEMO ONLY and are not invoices or payment records.
- The product is a prototype and does not replace qualified technical judgement, manufacturer documentation or applicable safety procedures.

## Project documentation

- [Dual execution plan](./Ustaad_AI_Dual_Execution_Plan.md)
- [Backend setup and API notes](./backend/README.md)
- [Source pack](./source-pack/)

---

<div align="center">

**Built for the people who keep things running.**

*Bolo. Dikhao. Samajho.*

</div>
