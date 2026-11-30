# Troubleshooting

This document covers common local-development and hosted-demo problems. Do not work around a failure by disabling validation, weakening safety checks or allowing wildcard CORS.

## 1. Frontend cannot reach Ustaad

**Typical message:** “Could not reach Ustaad. Check your connection and try again.”

Check:

1. Is the backend process running?
2. Does `GET /health` return HTTP 200?
3. Is `NEXT_PUBLIC_API_BASE_URL` set to the correct backend origin?
4. Did you restart Next.js after changing `frontend/.env.local`?
5. Is the browser showing a CORS error or a network error?

Local API check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

For production, check https://ustaad-ai-api.onrender.com/health.

## 2. CORS errors

**Typical browser message:** “No 'Access-Control-Allow-Origin' header is present” or a failed preflight request.

CORS is an origin allowlist. The origin is only the scheme, hostname and optional port.

Correct:
- `https://your-app.vercel.app`
- `http://localhost:3000`

Incorrect:
- `https://your-app.vercel.app/workspace`
- `https://your-app.vercel.app/` (trailing slash should be removed in configuration)
- `*` (do not use as a production workaround)

Fix:

1. Inspect the browser console and copy the exact request **Origin**.
2. Add that origin to Render's `CORS_ORIGINS` variable, comma-separated.
3. Do not include a path.
4. Save the environment variable and wait for Render to finish the resulting deployment/restart.
5. Retry the request and inspect the OPTIONS preflight response.

Example local setting:

```dotenv
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

A Vercel preview deployment has its own hostname. A new preview origin is not automatically allowed merely because the production domain is allowed. Only add preview domains that are intentionally being used.

## 3. Render cold start or slow first request

The free Render service may take time to wake after inactivity. The first request can be slower than subsequent requests.

- Open the health endpoint and wait for it to respond.
- Retry the workflow after health is ready.
- Do not interpret a cold start as a diagnosis or billing failure without checking the API response.
- If the health endpoint remains unavailable, inspect Render service events and logs before changing code.

Health endpoint: https://ustaad-ai-api.onrender.com/health

## 4. Gemini authentication or provider errors

Symptoms may include a missing API key, provider authentication failure, rate limiting, timeout or a safe API error envelope.

Check:

- `GEMINI_API_KEY` is present in the backend environment (locally in `backend/.env`, hosted in Render environment settings).
- The key is active and permitted to call the configured models.
- `GEMINI_MODEL` and `GEMINI_TTS_MODEL` are valid for the account/project.
- Render has completed a restart after environment changes.
- Provider failures are not being caused by quota/rate limits.

Never print the key or paste it into logs, tickets or chat. Report the endpoint, timestamp, HTTP status, error code and request ID instead.

## 5. HTTP 429 / rate limit

A 429 indicates a provider quota/rate limit or other rate-limiting response.

- Avoid repeatedly clicking submit; repeated retries can make the limit worse.
- Wait before retrying.
- Keep the original recording if the UI allows retrying it.
- Capture the request ID and approximate time for diagnosis.
- Do not switch to an unreviewed provider/model during a release freeze.

## 6. Invalid audio upload

The backend expects RIFF/WAVE audio with:

- PCM 16-bit samples
- Mono channel
- 16,000 Hz sample rate
- Maximum duration: 15 seconds
- Maximum file size: 2 MiB

A file extension alone does not make an audio file valid. Re-record using the application or convert the source to the supported format. Do not bypass backend validation.

## 7. Invalid image upload

The diagnosis image must be a valid JPEG.

- Maximum upload size: 1.5 MiB.
- Maximum decoded image size: 20 megapixels.
- The backend normalizes orientation, resizes and re-encodes the image in memory.

Try a smaller JPEG if the upload is rejected. PNG, HEIC and renamed non-JPEG files are not accepted by this endpoint.

## 8. Microphone permission or no recording

- Use a secure context: localhost or HTTPS.
- Allow microphone access in the browser's site settings.
- Confirm the intended microphone is selected in operating-system settings.
- Close other applications that may exclusively hold the microphone.
- Reload the page after changing browser permissions.
- If recording is silent, test the microphone in another application before diagnosing Ustaad.

## 9. Diagnosis is ungrounded or asks for clarification

This is not automatically a system error. Ustaad intentionally withholds grounded claims when the extracted brand/code is ambiguous, unsupported, not present in the verified knowledge base or not supported by the transcript.

- Check that the recording clearly says the manufacturer and displayed code.
- Confirm the code from the equipment rating plate or display.
- Provide the exact model when available.
- Do not manually reinterpret an unverified code as a verified diagnosis.
- Do not expose repair steps that the backend withheld.

The knowledge base currently has a limited supported manufacturer/code scope. An unsupported result is preferable to an invented one.

## 10. Billing draft has a missing price or unresolved mention

This is an intentional review gate.

- A missing price remains `null`; Ustaad must not estimate it.
- Resolve every unsupported/ambiguous mention in the review UI.
- Confirm that the quantity, unit, item kind and unit price are correct.
- Submit the reviewed draft for backend confirmation.
- If any price or mention remains unresolved, the backend withholds the aggregate total and customer PDF eligibility.

The backend uses Python `Decimal` for authoritative calculations. Do not calculate or override the final amount in the browser.

## 11. TTS does not play

- Confirm the diagnosis response itself loaded.
- Check that the browser can play audio and is not muted.
- User-initiated playback may be required by browser autoplay policies.
- Check the `POST /api/tts` response and request ID.
- A provider timeout, quota limit or unavailable TTS model should be surfaced as a recoverable playback error.

Do not assume a diagnosis failure when only speech synthesis failed; the text diagnosis may still be available.

## 12. Useful diagnostics to collect

When reporting a reproducible issue, include:

- Environment: local, Vercel Preview or production.
- Browser and operating system.
- Page/route and action taken.
- Approximate timestamp and timezone.
- HTTP status and API error code.
- `X-Request-ID`, if returned.
- Whether `/health` succeeds.
- Relevant sanitized console output.

Never attach API keys, `.env` files, customer personal data, raw audio or private images to a public issue.

## 13. Escalation

If the problem persists:

1. Reproduce once with a fresh page load.
2. Capture the sanitized diagnostics above.
3. Check the relevant Render deployment/events and Vercel deployment status.
4. Open an issue or contact the project maintainer with the evidence.

Do not change production environment variables, deploy a rollback, merge a hotfix or weaken safety behaviour without maintainer approval.
