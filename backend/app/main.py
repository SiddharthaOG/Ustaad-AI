from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from uuid import uuid4

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from .config import cors_origins, service_version
from .knowledge import KnowledgeBase
from .media import MediaValidationError, validate_audio_upload, validate_image_upload
from .providers.dependencies import get_gemini_provider
from .providers.gemini import ProviderFailure
from .safety import safety_strings_approved
from .schemas import (
    ApiErrorResponse,
    BillExtractionRequest,
    BillTranscriptionResponse,
    BillConfirmRequest,
    BillConfirmResponse,
    BillExtractionResponse,
    DiagnosisResponse,
    HealthResponse,
    SupportedLanguage,
    TtsRequest,
)
from .services.billing import confirm_bill as confirm_bill_service
from .services.billing import extract_bill as extract_bill_service
from .services.billing import extract_bill_from_transcript, transcribe_bill_audio
from .services.diagnosis import diagnose as run_diagnosis


@asynccontextmanager
async def lifespan(application: FastAPI):
    yield
    provider = getattr(application.state, "gemini_provider", None)
    if provider is not None:
        await provider.aclose()


logger = logging.getLogger("ustaad.api")

app = FastAPI(
    title="Ustaad AI API",
    description="Voice-first diagnostic and billing co-pilot API.",
    version=service_version(),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        *cors_origins(),
        "https://ustaad-lqldnkvam-siddharthaog.vercel.app",
        "https://ustaad-ai-git-main-siddharthaog.vercel.app",
        "https://ustaad-5alz4mco4-siddharthaog.vercel.app",
        "https://ustaad-ji79jzs7h-siddharthaog.vercel.app",
        "https://ustaad-ai-git-feat-pdf-service-receipts-siddharthaog.vercel.app",
        "https://ustaad-ai-git-feat-presentation-landing-siddharthaog.vercel.app",
        "https://ustaad-9bcfp0itd-siddharthaog.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Accept", "Content-Type"],
)


@lru_cache(maxsize=1)
def get_knowledge_base() -> KnowledgeBase:
    return KnowledgeBase.load()


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


def api_error(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    details=None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid4()))
    payload = ApiErrorResponse(
        error={
            "code": code,
            "message": message,
            "request_id": request_id,
            "details": details,
        }
    )
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(payload.model_dump()),
        headers={"X-Request-ID": request_id},
    )


def not_ready(request: Request, operation: str) -> JSONResponse:
    return api_error(
        request,
        status_code=503,
        code="MODEL_ERROR",
        message=f"The {operation} service is not implemented yet.",
        details={"operation": operation, "phase": "backend-foundation"},
    )


@app.exception_handler(MediaValidationError)
async def media_validation_error_handler(request: Request, exc: MediaValidationError):
    return api_error(
        request,
        status_code=exc.status_code,
        code=exc.code,
        message=str(exc),
        details={"field": exc.field},
    )


@app.exception_handler(ProviderFailure)
async def provider_failure_handler(request: Request, exc: ProviderFailure):
    logger.warning(
        "AI provider request failed request_id=%s path=%s code=%s status=%s",
        getattr(request.state, "request_id", "unknown"),
        request.url.path,
        exc.code,
        exc.status_code,
    )
    return api_error(
        request,
        status_code=exc.status_code,
        code=exc.code,
        message=str(exc),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # Do not echo submitted values (which may contain customer or transcript data).
    safe_details = [
        {
            "location": [str(part) for part in error.get("loc", ())],
            "message": error.get("msg", "Invalid value."),
            "type": error.get("type", "validation_error"),
        }
        for error in exc.errors()
    ]
    return api_error(
        request,
        status_code=400,
        code="INVALID_REQUEST",
        message="The request contains invalid or missing fields.",
        details=safe_details,
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    # Log exception type and request metadata only; never log transcripts, audio, keys or provider payloads.
    logger.error(
        "Unhandled API error request_id=%s path=%s exception_type=%s",
        getattr(request.state, "request_id", "unknown"),
        request.url.path,
        type(exc).__name__,
    )
    return api_error(
        request,
        status_code=500,
        code="INTERNAL_ERROR",
        message="An unexpected server error occurred. Please try again.",
    )


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    return HealthResponse(version=service_version())


@app.post("/api/diagnose", response_model=DiagnosisResponse, tags=["diagnosis"])
async def diagnose(
    request: Request,
    audio: UploadFile = File(...),
    image: UploadFile | None = File(default=None),
    lang: SupportedLanguage = Form(default="hinglish"),
):
    validated_audio = await validate_audio_upload(audio)
    validated_image = await validate_image_upload(image) if image is not None else None
    provider = get_gemini_provider(request)
    return await run_diagnosis(
        audio=validated_audio,
        image=validated_image,
        language=lang,
        provider=provider,
        knowledge_base=get_knowledge_base(),
        safety_approved=safety_strings_approved(),
    )


@app.post("/api/bill", response_model=BillExtractionResponse, tags=["billing"])
async def extract_bill(
    request: Request,
    audio: UploadFile = File(...),
    lang: SupportedLanguage = Form(default="hinglish"),
    customer_name: str | None = Form(default=None, max_length=80),
):
    validated_audio = await validate_audio_upload(audio)
    provider = get_gemini_provider(request)
    return await extract_bill_service(
        audio=validated_audio,
        language=lang,
        customer_name=customer_name,
        provider=provider,
    )


@app.post("/api/bill/transcribe", response_model=BillTranscriptionResponse, tags=["billing"])
async def transcribe_bill(
    request: Request,
    audio: UploadFile = File(...),
    lang: SupportedLanguage = Form(default="hinglish"),
):
    validated_audio = await validate_audio_upload(audio)
    provider = get_gemini_provider(request)
    started = time.perf_counter()
    transcript = await transcribe_bill_audio(audio=validated_audio, language=lang, provider=provider)
    return BillTranscriptionResponse(
        transcript=transcript,
        provider="gemini",
        latency_ms=max(0, int((time.perf_counter() - started) * 1000)),
    )


@app.post("/api/bill/extract", response_model=BillExtractionResponse, tags=["billing"])
async def extract_bill_from_text(request: Request, payload: BillExtractionRequest):
    provider = get_gemini_provider(request)
    return await extract_bill_from_transcript(
        transcript=payload.transcript,
        customer_name=payload.customer_name,
        provider=provider,
    )


@app.post("/api/bill/confirm", response_model=BillConfirmResponse, tags=["billing"])
async def confirm_bill(request: Request, payload: BillConfirmRequest):
    try:
        return confirm_bill_service(payload)
    except ValueError:
        return api_error(
            request,
            status_code=400,
            code="INVALID_REQUEST",
            message="The bill amount exceeds the supported maximum.",
        )


@app.post("/api/tts", tags=["speech"])
async def text_to_speech(request: Request, payload: TtsRequest):
    provider = get_gemini_provider(request)
    audio = await provider.synthesize_speech(payload.text, payload.lang)
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )
