"""API routes for LabelLens food label analysis."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.datastructures import UploadFile as StarletteUploadFile

from config import get_settings
from models.schemas import AnalysisResponse, ErrorResponse, NutritionLabel
from pipeline.label_extractor import ExtractionError
from pipeline.pipeline import recalculate_from_label, run_pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["analysis"])

# Lightweight in-memory sliding-window rate limiter (per client IP).
_REQUEST_LOG: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(client_ip: str) -> None:
    limit = get_settings().rate_limit_per_minute
    if limit <= 0:
        return
    now = time.monotonic()
    window_start = now - 60.0
    bucket = _REQUEST_LOG[client_ip]
    while bucket and bucket[0] < window_start:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(
            status_code=429,
            detail=ErrorResponse(
                error_code="RATE_LIMITED",
                message="Too many analysis requests. Please wait a moment and try again.",
                suggestion="Try again in about a minute.",
            ).model_dump(),
        )
    bucket.append(now)


@router.get("/health")
async def health_check() -> dict:
    """Service readiness check without exposing secrets."""
    cfg = get_settings()
    return {
        "status": "ok",
        "service": "LabelLens API",
        "ai_configured": bool(cfg.anthropic_api_key and cfg.claude_model),
        "max_upload_size_mb": cfg.max_upload_size_mb,
    }


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_food_label(
    request: Request,
    file: UploadFile = File(..., description="Food label / nutrition table photo (JPEG, PNG, or WebP)"),
) -> AnalysisResponse:
    """Validate uploaded image, extract via Claude Vision, and return full analysis."""
    form = await request.form()
    if any(
        key != "file" and isinstance(value, StarletteUploadFile)
        for key, value in form.multi_items()
    ):
        raise HTTPException(
            status_code=422,
            detail=ErrorResponse(
                error_code="MULTIPLE_IMAGES_NOT_SUPPORTED",
                message="Only one image is supported per analysis.",
                suggestion="Include the nutrition facts and ingredients panels in the same image when possible.",
            ).model_dump(),
        )

    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    try:
        return run_pipeline(file)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error_code="INVALID_IMAGE",
                message=str(exc),
                suggestion="Upload a clear JPEG, PNG, or WebP image under 10 MB.",
            ).model_dump(),
        ) from exc
    except ExtractionError as exc:
        status_map = {
            "AUTH_ERROR": 503,
            "MISSING_MODEL_CONFIG": 503,
            "RATE_LIMIT": 429,
            "TIMEOUT": 504,
            "NETWORK_ERROR": 502,
            "NOT_A_FOOD_LABEL": 422,
            "REFUSAL": 422,
            "INVALID_AI_RESPONSE": 422,
            "INVALID_EXTRACTION_DATA": 422,
            "INCOMPLETE_RESPONSE": 422,
        }
        status_code = status_map.get(exc.code, 502)
        raise HTTPException(
            status_code=status_code,
            detail=ErrorResponse(
                error_code=exc.code,
                message=exc.message,
                suggestion=exc.suggestion,
            ).model_dump(),
        ) from exc
    except RuntimeError as exc:
        logger.error("Runtime configuration or upload error: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse(
                error_code="SERVICE_UNAVAILABLE",
                message="The analysis service is currently unavailable.",
                suggestion="Verify backend configuration (ANTHROPIC_API_KEY and CLAUDE_MODEL) and try again.",
            ).model_dump(),
        ) from exc
    except Exception:
        logger.exception("Unexpected error during food label analysis")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error_code="INTERNAL_ERROR",
                message="Something went wrong while analyzing your food label.",
                suggestion="Please try again with a different photo.",
            ).model_dump(),
        )


@router.post("/recalculate", response_model=AnalysisResponse)
async def recalculate_report(label: NutritionLabel) -> AnalysisResponse:
    """Recalculate nutrition assessments and score from user-edited label data (no AI call)."""
    try:
        return recalculate_from_label(label)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error_code="INVALID_LABEL_DATA",
                message=str(exc),
                suggestion="Check for negative numbers or inconsistent serving values.",
            ).model_dump(),
        ) from exc
