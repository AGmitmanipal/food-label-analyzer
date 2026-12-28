"""Upload validated images to Anthropic's Files API and always delete them afterward."""

from __future__ import annotations

import logging

from config import get_anthropic_client, get_settings
from pipeline.image_validator import ValidatedImage

logger = logging.getLogger(__name__)


def upload_validated_image(image: ValidatedImage, client=None) -> str:
    """Upload sanitized image bytes (no Base64) and return the Anthropic file ID."""
    anthropic_client = client if client is not None else get_anthropic_client()
    timeout = get_settings().anthropic_timeout_seconds

    uploaded = anthropic_client.files.upload(
        file=(image.filename, image.content, image.content_type),
        timeout=timeout,
    )
    if not getattr(uploaded, "id", None):
        raise RuntimeError("Anthropic Files API did not return a file ID")

    logger.info("Uploaded image (id=%s)", uploaded.id)
    return uploaded.id


def delete_file(file_id: str, client=None) -> bool:
    """Delete an uploaded file from Anthropic's Files API. Returns True if deleted."""
    if not file_id:
        return False

    anthropic_client = client if client is not None else get_anthropic_client()
    timeout = get_settings().anthropic_timeout_seconds

    try:
        anthropic_client.files.delete(file_id, timeout=timeout)
        logger.info("Deleted file (id=%s)", file_id)
        return True
    except Exception as exc:
        # Don't hide the main pipeline error if cleanup fails.
        logger.error("Failed to delete file (id=%s): %s", file_id, type(exc).__name__)
        return False
