# Frontend Scope and Current Integration

This document describes the implemented frontend contract, not the original mock-only build plan.

## Product routes

- `/`: pitch-deck-aligned landing page, onboarding guide and calls to action.
- `/workspace`: diagnosis and billing workspace with three guided workshop stories.
- `/signup`: intentionally non-functional sign-up placeholder; authentication is outside the current MVP.

## Diagnosis golden path

1. Record or upload PCM16 mono 16 kHz WAV (maximum 15 seconds / 2 MiB).
2. Optionally attach a JPEG equipment photo (maximum 1.5 MiB).
3. Review playback and optionally enable the browser transcript preview with explicit opt-in.
4. Submit to `POST /api/diagnose` through the central API client.
5. Normalize the response defensively. Only verified knowledge-base matches are presented as grounded; safety guidance precedes any supported repair steps.
6. Request spoken narration through `POST /api/tts` where available.
7. Carry customer/job context into billing without claiming that a repair or payment occurred.

## Billing golden path

1. Record or upload a supported WAV.
2. Transcribe through `POST /api/bill/transcribe`; the transcript remains editable and is treated as a draft.
3. Extract candidate line items through `POST /api/bill/extract`.
4. Review part/labour type, description, quantity, unit and unit price. Missing prices stay unresolved.
5. Review every unsupported mention. Numeric spoken totals are compared with the itemised estimate; the user can add a missing charge, explicitly ignore a mismatching spoken total, or mark a matching total reviewed. Incomplete line items cannot be dismissed.
6. Confirm through `POST /api/bill/confirm`. The backend revalidates all fields and calculates every amount with `Decimal`.
7. Generate a customer-copy PDF only from a complete backend-confirmed response. The PDF is not a GST invoice or payment receipt.

## Guided stories

- **Rajesh:** experienced AC technician; manufacturer-scoped CH67 evidence, model applicability and safety review.
- **Amit:** homeowner considering unsafe DIY electrical work; safety-first response and qualified-technician escalation.
- **Imran:** commercial refrigerator issue; equipment-specific intake, perishable-stock considerations and escalation when evidence is insufficient.

Story data and sample bills are fictional. Sample billing fixtures are visibly marked DEMO ONLY and are sent through the real confirmation endpoint for arithmetic validation; no production invoice or payment record is created.

## Interaction and trust rules

- Keep network calls in `src/lib/api/client.ts` and use the shared typed contracts.
- Frontend media checks are for user experience; backend validation is authoritative.
- Browser estimates are provisional; backend confirmation is authoritative.
- Never let model output authorise a diagnosis, safety instruction, price or total.
- Keep audio/image bytes in memory; local recent-bill storage must not include media bytes.
- Switching workflows must stop the inactive recorder and prevent stale requests from overwriting newer state.

## Verification

Run `npm test`, `npm run lint`, `npx tsc --noEmit` and `npm run build` from `frontend/`. These checks do not replace manual browser/device checks for microphone permissions, recording quality, TTS pronunciation or print-to-PDF behaviour.
