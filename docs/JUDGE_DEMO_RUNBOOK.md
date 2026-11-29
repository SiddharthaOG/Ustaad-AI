# Ustaad AI ? Judge Demo Runbook

## 90?120 second presentation

**0:00?0:15 ? The problem and promise**

?Repair work starts with incomplete information: a customer describes a symptom, the technician has to interpret it, and the customer needs to understand what happens next. Ustaad AI is a voice-first workshop copilot. It turns the complaint into an evidence-led diagnosis and a reviewable service workflow. It should show uncertainty rather than pretend to know.?

**0:15?0:30 ? Start with Rajesh**

?Here is Rajesh, an experienced technician. I?ll capture the complaint in the technician?s own words, listen back, and add the useful details. The recording is sent to the connected diagnosis API; this is not a canned diagnosis screen.?

**0:30?0:50 ? Show the diagnosis**

?Ustaad returns the transcript, the extracted code, its grounding status and the manufacturer reference. A code is only presented as grounded when the backend?s manufacturer/code and transcript checks pass. We still call out that the exact model must be checked and that a reference match is not proof of a failed component.?

**0:50?1:10 ? Explain the decision**

?The customer explanation says what the fault description means, what the next diagnostic checks are for, and what remains unknown. The ?Why this diagnosis?? panel exposes the transcript, code, source, backend match conditions, missing evidence and limits. This is built from the actual response and backend rules?not a second model inventing a reason after the fact.?

**1:10?1:35 ? Close the service loop**

?After the findings are reviewed and acknowledged, the workflow carries the customer and job context into billing. The bill uses sample fixture items in this guided demo. Every line and price must be reviewed and backend-confirmed; the resulting PDF is clearly marked DEMO ONLY. It is not represented as a real customer transaction.?

**1:35?1:55 ? Show the safety boundary**

?The other stories test different failure modes: Amit?s unsafe DIY request should trigger a safety-first handoff, while Imran?s commercial refrigerator complaint must prioritise food safety and must not borrow an air-conditioner fault reference. If the backend cannot ground a result, Ustaad says so and withholds repair instructions.?

Target delivery: 100?115 seconds. Do not rush the evidence panel or billing disclaimer.

## Scenario validation checklist

- **Rajesh:** confirm the recording contains the make, exact model from the rating plate, and displayed code. Confirm the transcript supports the extracted code; inspect the source and model-applicability caveat. Never claim CH67 is model-specific unless the exact model manual confirms it.
- **Amit:** keep the safety-first callout visible. Do not touch exposed wiring or bypass a safety device. Verify clarification/unverified states do not expose repair steps.
- **Imran:** include current and target temperatures, duration, stock type, make/model and code. Verify the response does not reuse split-AC guidance; keep food-protection instructions visible and escalate to a qualified refrigeration technician.
- **Every scenario:** start a fresh run; record, retake, clear and re-record; play the final take; submit; inspect loading/error/success states; review grounding and source; acknowledge findings; continue to sample billing; confirm that the prior scenario's customer, job and bill state do not leak into the next run.

## Fallback recording protocol

A fallback recording still needs to be created from a successful, real hosted run. Do not imply that a prerecorded clip is live.

1. Capture one clean Rajesh walkthrough after the hosted Preview and diagnosis API are both healthy.
2. Include the landing-page opening, scenario selection, a real microphone recording, API response, customer explanation, reasoning panel and the clearly labelled sample PDF flow.
3. Keep a short uncut copy and a 90?120 second judge cut. Preserve the visible Preview URL/build identifier in the capture notes.
4. If the live API fails during judging, say that the next segment is a prerecorded capture. Do not fabricate a successful response or hide an unverified result.
5. Keep a second fallback: a screenshot/slide of the three expected scenario outcomes and the source/grounding boundary.

## Release checks

- Run npm test, npm run lint and npm run build in frontend/.
- Test Preview at 360px, 390px, tablet and desktop; test the same flow on a physical phone before the event.
- Run all three scenarios against the hosted Preview with real recordings. Local fixtures and source inspection do not count as live end-to-end verification.
- Keep changes on the development branch. Do not merge to main or deploy production until the hosted walkthrough passes.
