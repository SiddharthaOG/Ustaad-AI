# Ustaad Workshop Console

## Product behavior

The Workshop Console is mounted in the root layout, so it remains available across the landing page, workspace and sign-up routes. It supports typed commands and browser speech recognition (Hindi/Hinglish or English), visible interim transcript, spoken replies, and explicit ready/listening/processing/speaking states.

## Shared action registry

`frontend/src/lib/assistant/command-router.ts` is the single intent registry. New commands should be added there and mapped to an explicit application action in `workshop-console.tsx`. Current intents: help/capabilities, back navigation, sign-up, current-page guidance, workflow overview, diagnosis navigation and billing navigation. English and a small set of Hinglish phrases are covered.

## Context and safety

On the workspace route, the console reads the selected workflow tab and the visible diagnosis result text. It can summarize visible content and point the technician to verification, evidence, source and safety guidance. It does not infer missing diagnosis details, call a model, set prices, create line items, submit a bill, or share a receipt. When a completed diagnosis is carried into billing, the recorded complaint, extracted equipment code, grounded source (when present) and verification status are prefilled as editable job notes. The technician still supplies and reviews every bill item and price. Billing and diagnosis remain in their existing UI flows.

The root-level `WorkshopProvider` owns the selected workspace mode. The console and workspace tabs use the same context, so switching workflows works both before and after the workspace mounts and survives route changes.

## Browser limitations

Speech recognition availability and accuracy depend on the browser and its speech provider. Text input remains available when speech recognition is unsupported or denied. Spoken replies use the browser Speech Synthesis API and can be disabled in the console. Speech recognition is one-shot rather than continuous wake-word listening; the console does not listen in the background.

## Verification

- `npm run test:assistant` checks intent routing for English and Hinglish phrases.
- `npx tsc --noEmit`, `npm run lint`, `npm test` and `npm run build` are the release checks.
- Manually verify route navigation, tab switching, Escape-to-close, voice permission denial, browser speech support, and context responses with both empty and completed diagnosis states.
