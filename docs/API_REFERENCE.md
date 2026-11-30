# Ustaad AI API Reference

Base URL for local development: `http://127.0.0.1:8000`

Production API: `https://ustaad-ai-api.onrender.com`

Interactive OpenAPI documentation is available at `/docs` when the service is running. The live OpenAPI schema is the final authority if this guide and the implementation ever differ.

## General conventions

- Request/response body formats are JSON unless stated otherwise.
- Audio endpoints use multipart form data.
- Successful JSON responses use the response models described below.
- Error responses use the standard `error` envelope.
- The API returns an `X-Request-ID` header for correlation.
- Supported language values: `hi`, `hinglish`, `en`.
- Audio and image uploads are validated and processed in memory.

### Standard error shape

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request contains invalid or missing fields.",
    "request_id": "request-uuid",
    "details": null
  }
}
```

Validation errors do not echo submitted customer or transcript values. Common error codes include:

| Code | Meaning |
|---|---|
| `INVALID_REQUEST` | Request fields failed validation |
| `AUDIO_INVALID` | Audio file is malformed or does not meet format requirements |
| `IMAGE_INVALID` | Image is not a valid supported JPEG |
| `UNSUPPORTED_MEDIA_TYPE` | Uploaded media type is unsupported |
| `FILE_TOO_LARGE` | Upload exceeds configured size limits |
| `MODEL_ERROR` / provider-specific code | AI provider request failed |
| `MODEL_BAD_OUTPUT` | Provider returned an invalid structured result |
| `INTERNAL_ERROR` | Unexpected server error |

## 1. Health

`GET /health`

No request body.

Example response:

```json
{
  "status": "ok",
  "service": "ustaad-ai-api",
  "version": "0.1.0"
}
```

Use this endpoint to check service availability. It does not prove that Gemini credentials or every AI endpoint are healthy.

## 2. Diagnose

`POST /api/diagnose`

Content type: `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---:|---|
| `audio` | file | Yes | PCM16 mono 16 kHz WAV, max 15 seconds / 2 MiB |
| `image` | file | No | JPEG equipment photo, max 1.5 MiB |
| `lang` | string | No | `hi`, `hinglish` or `en`; defaults to `hinglish` |

Example response shape:

```json
{
  "transcript": "AC mein CH05 error aa raha hai",
  "detected_code": "CH05",
  "kb_id": "lg-example-ch05",
  "grounded": true,
  "needs_confirmation": false,
  "confirm_question": null,
  "error_meaning": "Communication problem between indoor and outdoor units",
  "probable_causes": [],
  "safety_alert": "Switch off power before inspection.",
  "steps": [],
  "spoken_summary": "The detected code...",
  "source": "https://manufacturer.example/manual",
  "photo_note": null,
  "provider": "gemini",
  "latency_ms": 1200
}
```

The values above illustrate the response structure only; they are not a guaranteed diagnosis or a universal fault-code mapping.

Important guarantees:

- The model proposes a candidate; backend checks determine whether it is grounded.
- A grounded result must pass transcript/confidence checks and match a verified manufacturer-scoped knowledge-base entry.
- Images can contribute cautious physical observations but cannot independently ground a fault code.
- Safety guidance is applied independently of grounding.
- At most four repair/check steps are returned.
- Unsupported or ambiguous candidates remain ungrounded and may require clarification.

## 3. Text to speech

`POST /api/tts`

Content type: `application/json`

Request:

```json
{
  "text": "Please switch off the power before inspection.",
  "lang": "hinglish"
}
```

| Field | Type | Required | Constraints |
|---|---|---:|---|
| `text` | string | Yes | 1–1200 characters after trimming |
| `lang` | string | No | `hi`, `hinglish`, `en`; defaults to `hinglish` |

Success response:

- HTTP 200
- Content type: `audio/wav`
- Body: generated WAV bytes
- Response includes `Cache-Control: no-store`

Provider errors use the standard JSON error envelope.

## 4. Extract bill from audio (combined compatibility endpoint)

`POST /api/bill`

Content type: `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---:|---|
| `audio` | file | Yes | Same supported WAV requirements as diagnosis |
| `lang` | string | No | `hi`, `hinglish` or `en`; defaults to `hinglish` |
| `customer_name` | string | No | Optional customer name, max 80 characters |

Example response:

```json
{
  "transcript": "One capacitor, 250 rupees, and labour 500",
  "customer": null,
  "items": [
    {
      "name": "capacitor",
      "qty": "1",
      "unit": "piece",
      "unit_price": "250.00",
      "kind": "part",
      "needs_confirmation": false
    },
    {
      "name": "labour",
      "qty": "1",
      "unit": "job",
      "unit_price": "500.00",
      "kind": "labour",
      "needs_confirmation": false
    }
  ],
  "unsupported_mentions": [],
  "total": null,
  "total_complete": false,
  "provider": "gemini",
  "latency_ms": 1500
}
```

Extraction always produces an editable draft. It does not confirm or calculate a total, even if all extracted prices are present.

## 5. Transcribe bill audio

`POST /api/bill/transcribe`

Content type: `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---:|---|
| `audio` | file | Yes | Supported PCM16 mono 16 kHz WAV |
| `lang` | string | No | `hi`, `hinglish` or `en`; defaults to `hinglish` |

Example response:

```json
{
  "transcript": "One capacitor, 250 rupees, labour 500",
  "provider": "gemini",
  "latency_ms": 900
}
```

This route returns a transcript only. The frontend can let the technician review/edit it before extraction.

## 6. Extract bill from reviewed transcript

`POST /api/bill/extract`

Content type: `application/json`

Request:

```json
{
  "transcript": "One capacitor, 250 rupees, labour 500",
  "customer_name": "Sample Customer"
}
```

| Field | Type | Required | Constraints |
|---|---|---:|---|
| `transcript` | string | Yes | 1–1200 characters after trimming |
| `customer_name` | string or null | No | Max 80 characters |

Response shape is the same as the bill extraction response above. This route also returns a draft with `total: null` and `total_complete: false`.

The model must not invent missing prices, items, quantities or charges. Unsupported or ambiguous mentions are returned for technician review.

## 7. Confirm bill

`POST /api/bill/confirm`

Content type: `application/json`

Request:

```json
{
  "customer": "Sample Customer",
  "items": [
    {
      "name": "capacitor",
      "qty": "1",
      "unit": "piece",
      "unit_price": "250.00",
      "kind": "part"
    },
    {
      "name": "labour",
      "qty": "1",
      "unit": "job",
      "unit_price": "500.00",
      "kind": "labour"
    }
  ],
  "unsupported_mentions": []
}
```

Request constraints:

- `customer`: optional string, max 80 characters.
- `items`: 1–50 items.
- `name`: non-empty string, max 100 characters.
- `qty`: positive decimal string, up to three decimal places.
- `unit`: non-empty string, max 30 characters.
- `unit_price`: decimal string or null, non-negative, up to two decimal places.
- `kind`: `part` or `labour`.
- `unsupported_mentions`: 0–25 unresolved notes.

Do not send client-calculated totals, line totals or completion flags. The strict request schema rejects extra fields.

Complete response example:

```json
{
  "customer": "Sample Customer",
  "items": [
    {
      "name": "capacitor",
      "qty": "1",
      "unit": "piece",
      "unit_price": "250.00",
      "kind": "part",
      "needs_confirmation": false,
      "line_total": "250.00"
    },
    {
      "name": "labour",
      "qty": "1",
      "unit": "job",
      "unit_price": "500.00",
      "kind": "labour",
      "needs_confirmation": false,
      "line_total": "500.00"
    }
  ],
  "subtotal": "750.00",
  "total": "750.00",
  "total_complete": true
}
```

Incomplete response behaviour:

- If any unit price is `null`, that line has `needs_confirmation: true` and `line_total: null`.
- If any price is missing or `unsupported_mentions` is non-empty, `subtotal` and `total` are `null`, and `total_complete` is `false`.
- The frontend must not create a customer-copy PDF until confirmation is complete.
- The backend recalculates using Python `Decimal`; it does not trust browser arithmetic.
- Money is rounded to paise using `ROUND_HALF_UP`.
- GST/tax and discount arithmetic are not supported by this MVP.

## Media limits

| Input | Accepted format | Limit |
|---|---|---|
| Diagnosis / billing audio | RIFF/WAVE, uncompressed PCM16, mono, 16 kHz | 15 seconds, 2 MiB |
| Diagnosis image | JPEG | 1.5 MiB upload, 20 megapixels decoded |

## Privacy and operational notes

- Audio/image uploads are not persisted by the backend.
- Do not log raw media, transcripts, customer data, API keys or provider payloads.
- Use the `X-Request-ID` header when correlating a failure with server logs.
- The PDF is rendered client-side from a complete confirmed response. The backend does not send WhatsApp messages, persist bills or issue GST invoices.
