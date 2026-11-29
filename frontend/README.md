# Ustaad AI ? Frontend

Next.js App Router, React and TypeScript frontend for the live Ustaad AI prototype.

## Routes

- `/` ? product landing page, onboarding guide and three workshop-story entry points.
- `/workspace` ? live diagnosis, guided Rajesh/Amit/Imran stories, and billing workflow.
- `/signup` ? transparent sign-up placeholder; authentication is not implemented.

## Implemented workflows

### Diagnosis

- Browser microphone recording, playback, retake and clear (15-second cap).
- PCM16 mono 16 kHz WAV upload and optional JPEG equipment photo.
- Optional, explicitly enabled browser transcript preview (Hindi or Indian English); this is not the backend transcript.
- Live FastAPI diagnosis, defensive response normalization, verified-source display, safety-first result layout and TTS playback.
- Unverified or incomplete results do not expose unsupported repair steps.

### Billing

- WAV recording/upload, staged backend transcription, editable transcript and structured extraction.
- Editable part/labour lines, explicit unit-price review, unresolved-mention decisions and provisional browser estimate.
- Backend-authoritative Decimal confirmation; no total is trusted from the browser or model.
- Customer-copy PDF through the browser print dialog, available only after complete backend confirmation. PDFs state that GST is excluded and payment is not recorded.
- Four sample fixtures support the guided stories. They are labelled DEMO ONLY and still use the real backend confirmation endpoint; they do not create invoices or payment records.
- Recent bill drafts are stored locally. Audio and image bytes are not persisted by the frontend.

## Local development

Install Node.js 22+, then from this directory:

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` to the FastAPI origin (default `http://localhost:8000`). This is a public build-time URL, not a secret. Start the backend separately; see [backend setup](../backend/README.md).

## Validation

```powershell
npm test
npm run lint
npx tsc --noEmit
npm run build
```

`npm test` covers WAV encoding/resampling, strict media validation, diagnosis safety/normalization scenarios, billing fixtures and mention review states, API-client contracts/errors/cancellation, and TTS UI wiring.

## Deployment

Vercel Preview builds are created from feature branches. Production is built from `main`. Configure `NEXT_PUBLIC_API_BASE_URL` for the relevant Vercel environment and allow that exact site origin in the Render `CORS_ORIGINS` list. Never put provider secrets in `NEXT_PUBLIC_*` variables.
