"""Tests for Pillow image validation and sanitization."""

from __future__ import annotations

import io
from types import SimpleNamespace

import pytest
from PIL import Image

from pipeline.image_validator import validate_image, validate_image_bytes
from tests.conftest import make_image_bytes


def test_accepts_valid_jpeg_png_webp():
    for fmt, expected_mime in [
        ("JPEG", "image/jpeg"),
        ("PNG", "image/png"),
        ("WEBP", "image/webp"),
    ]:
        raw = make_image_bytes(fmt=fmt)
        validated = validate_image_bytes(raw, content_type=expected_mime, filename=f"label.{fmt.lower()}")
        assert validated.content_type == expected_mime
        assert validated.width == 200
        assert validated.height == 200
        assert len(validated.content) > 0


def test_rejects_empty_file():
    with pytest.raises(ValueError, match="non-empty"):
        validate_image_bytes(b"")


def test_rejects_corrupted_image():
    with pytest.raises(ValueError, match="corrupted|valid image"):
        validate_image_bytes(b"not-a-real-image-bytes", content_type="image/jpeg")


def test_rejects_unsupported_format_gif():
    raw = make_image_bytes(fmt="GIF")
    with pytest.raises(ValueError, match="Unsupported image format"):
        validate_image_bytes(raw, content_type="image/gif")


def test_rejects_mime_mismatch():
    raw = make_image_bytes(fmt="PNG")
    with pytest.raises(ValueError, match="do not match"):
        validate_image_bytes(raw, content_type="image/jpeg")


def test_rejects_oversized_file():
    raw = make_image_bytes(fmt="PNG")
    with pytest.raises(ValueError, match="MB or smaller"):
        validate_image_bytes(raw, max_size_bytes=50)


def test_rejects_dimension_limit():
    raw = make_image_bytes(fmt="PNG", size=(500, 100))
    with pytest.raises(ValueError, match="dimensions"):
        validate_image_bytes(raw, max_dimension=300)


def test_resets_file_pointer():
    raw = make_image_bytes(fmt="PNG")
    stream = io.BytesIO(raw)
    upload = SimpleNamespace(file=stream, content_type="image/png", filename="test.png")
    validated = validate_image(upload)
    assert validated.image_format == "png"
    assert stream.tell() == 0
