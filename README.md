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

Billing:
WAV capture -> backend transcription -> editable transcript
  -> structured candidate extraction -> technician review
  -> backend Decimal confirmation -> customer-copy PDF
```

Gemini interprets the input; it is not the authority for fault-code facts, citations, safety policy or bill arithmetic. Backend and application logic enforce those boundaries.

## Repository layout

```text
Ustaad-AI/
├── frontend/                 # Next.js application
│   ├── src/app/              # Landing page and workspace
│   ├── src/lib/api/          # API client and TypeScript contracts
│   └── scripts/              # Frontend regression checks
├── backend/                  # FastAPI service
│   ├── app/                  # API, providers, validation and services
│   ├── data/                 # Knowledge and safety datasets
│   └── tests/                # Backend tests
├── docs/                     # Setup, API, troubleshooting and product docs
├── source-pack/              # Reference material and source datasets
├── docker-compose.yml
└── CONTRIBUTING.md
```

## Run locally

For the full native setup, environment configuration and Docker instructions, see the [Local Development Guide](./docs/LOCAL_DEVELOPMENT.md).

Quick start (PowerShell):

```powershell
# Backend: from repository root
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt
Copy-Item backend\.env.example backend\.env
# Add GEMINI_API_KEY to backend/.env
uvicorn app.main:app --app-dir backend --env-file backend/.env --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
Set-Location frontend
npm ci
# Optional: create .env.local with NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
npm run dev
```

Open http://localhost:3000. The API and interactive docs are at http://127.0.0.1:8000 and http://127.0.0.1:8000/docs.

## Tests

Run frontend checks from `frontend/`:

```bash
npm test
npm run lint
npx tsc --noEmit
npm run build
```

Run backend checks from the repository root with the virtual environment active:

```bash
python -m compileall -q backend/app backend/tests
python -m pytest -q backend/tests
```

The automated backend tests mock provider responses. They validate application behaviour without proving live Gemini availability.

## Deployment

- Frontend: [Vercel production](https://ustaad-ai-dun.vercel.app/)
- Backend: [Render API](https://ustaad-ai-api.onrender.com/)
- Health check: [API health](https://ustaad-ai-api.onrender.com/health)

Production configuration is maintained by the project owner. The browser-facing Vercel variable is `NEXT_PUBLIC_API_BASE_URL`; Render's `CORS_ORIGINS` must contain the exact allowed frontend origins (scheme + host, no path). See the [Troubleshooting Guide](./docs/TROUBLESHOOTING.md#cors-errors) before diagnosing a browser CORS failure.

## Documentation

- [Local Development Guide](./docs/LOCAL_DEVELOPMENT.md)
- [API Reference](./docs/API_REFERENCE.md)
- [Troubleshooting](./docs/TROUBLESHOOTING.md)
- [Backend architecture and setup](./backend/README.md)
- [Judge Demo Runbook](./docs/JUDGE_DEMO_RUNBOOK.md)
- [Frontend audit](./docs/FRONTEND_AUDIT.md)
- [Contributing Guide](./CONTRIBUTING.md)

## Scope and limitations

- Diagnosis grounding is limited to entries that pass backend verification rules. Unsupported equipment or codes must remain ungrounded.
- The current verified knowledge base has limited manufacturer and fault-code coverage; it is not a universal repair database.
- Hindi/Hinglish speech quality can vary by model and input; generated audio should be reviewed before relying on it.
- The workshop narratives contain fictional customers and scenario data for demonstration.
- The product is a prototype and does not replace qualified technical judgement, manufacturer documentation or applicable safety procedures.
- No authentication, database-backed bill history, persistent media storage or WhatsApp delivery integration is included in this MVP.

---

<div align="center">

**Built for the people who keep things running.**

*Bolo. Dikhao. Samajho.*

</div>
