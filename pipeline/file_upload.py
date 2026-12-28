"""Anthropic Files API upload and guaranteed cleanup helpers."""

from __future__ import annotations

import logging
import time
from typing import Iterable

from anthropic import APIConnectionError, APITimeoutError, RateLimitError

from config import get_anthropic_client, get_settings
from pipeline.image_validator import ValidatedImage

logger = logging.getLogger(__name__)

MAX_RETRIES = 2
RETRY_BASE_DELAY_SECONDS = 0.75


def _is_retryable(exc: Exception) -> bool:
    return isinstance(exc, (APIConnectionError, APITimeoutError, RateLimitError))


def upload_validated_image(image: ValidatedImage, client=None) -> str:
    """Upload sanitized image bytes to Anthropic's Files API and return the file ID.

    Does NOT convert images to Base64. Uses bounded retries for transient errors.
    """
    anthropic_client = client if client is not None else get_anthropic_client()
    timeout = get_settings().anthropic_timeout_seconds

    last_exc: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            uploaded = anthropic_client.files.upload(
                file=(image.filename, image.content, image.content_type),
                timeout=timeout,
            )
            file_id = getattr(uploaded, "id", None)
            if not file_id:
                raise RuntimeError("Anthropic Files API did not return a file ID")
            logger.info("Uploaded image to Anthropic Files API (id=%s)", file_id)
            return file_id
        except Exception as exc:
            last_exc = exc
            if attempt < MAX_RETRIES and _is_retryable(exc):
                delay = RETRY_BASE_DELAY_SECONDS * (2**attempt)
                logger.warning(
                    "Transient upload error (attempt %d/%d); retrying in %.2fs",
                    attempt + 1,
                    MAX_RETRIES + 1,
                    delay,
                )
                time.sleep(delay)
                continue
            break

    raise RuntimeError("Failed to upload image for analysis.") from last_exc


def delete_file(file_id: str, client=None) -> bool:
    """Delete an uploaded file from Anthropic's Files API. Returns True on success."""
    if not file_id:
        return False

    anthropic_client = client if client is not None else get_anthropic_client()
    timeout = get_settings().anthropic_timeout_seconds

    for attempt in range(MAX_RETRIES + 1):
        try:
            anthropic_client.files.delete(file_id, timeout=timeout)
            logger.info("Deleted Anthropic file (id=%s)", file_id)
            return True
        except Exception as exc:
            if attempt < MAX_RETRIES and _is_retryable(exc):
                time.sleep(RETRY_BASE_DELAY_SECONDS * (2**attempt))
                continue
            # Never mask the primary pipeline error if cleanup fails; log for follow-up.
            logger.error("Failed to delete Anthropic file (id=%s): %s", file_id, type(exc).__name__)
            return False
    return False


def delete_files(file_ids: Iterable[str], client=None) -> None:
    """Best-effort cleanup for one or more Anthropic file IDs."""
    for file_id in file_ids:
        delete_file(file_id, client=client)
