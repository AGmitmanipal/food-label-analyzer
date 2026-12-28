"""FastAPI application entry point for LabelLens."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from config import configure_logging, get_settings
from models.schemas import ErrorResponse
from routes.analyze import router as analyze_router

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title="LabelLens API",
    description="AI-powered food label analyzer using Anthropic Claude Vision, Files API, and deterministic nutrition calculations.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    logger.warning("Request validation error (%d issues)", len(exc.errors()))
    return JSONResponse(
        status_code=422,
        content={
            "detail": ErrorResponse(
                error_code="VALIDATION_ERROR",
                message="The submitted request was missing required fields or contained invalid values.",
                suggestion="Make sure you attached a valid food label image.",
            ).model_dump()
        },
    )


@app.get("/health")
async def root_health() -> dict:
    return {"status": "ok", "service": "LabelLens API"}


app.include_router(analyze_router)

# Keep serving legacy static folder if present and requested directly.
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/legacy", StaticFiles(directory=static_dir, html=True), name="legacy")
