"""Strict image validation, sanitization, and metadata stripping using Pillow."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

from config import get_settings

ALLOWED_FORMATS = {"jpeg", "png", "webp"}
MIME_BY_FORMAT = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}
EXT_BY_FORMAT = {
    "jpeg": "jpg",
    "png": "png",
    "webp": "webp",
}
ALLOWED_MIME_TYPES = set(MIME_BY_FORMAT.values())


@dataclass
class ValidatedImage:
    """Sanitized image ready for upload to the Anthropic Files API."""

    content: bytes
    filename: str
    content_type: str
    image_format: str
    width: int
    height: int


def _safe_save_format(image: Image.Image, image_format: str) -> tuple[bytes, str, str]:
    """Re-encode image after EXIF orientation fix to strip metadata (EXIF/GPS/XMP)."""
    output = io.BytesIO()
    if image_format == "jpeg":
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        image.save(output, format="JPEG", quality=92, optimize=True)
        return output.getvalue(), "image/jpeg", "jpg"
    if image_format == "png":
        if image.mode not in ("RGB", "RGBA", "L", "LA", "P"):
            image = image.convert("RGB")
        image.save(output, format="PNG", optimize=True)
        return output.getvalue(), "image/png", "png"
    # webp
    if image.mode not in ("RGB", "RGBA", "L"):
        image = image.convert("RGB")
    image.save(output, format="WEBP", quality=90)
    return output.getvalue(), "image/webp", "webp"


def validate_image_bytes(
    data: bytes,
    content_type: str | None = None,
    filename: str | None = None,
    *,
    max_size_bytes: int | None = None,
    max_pixels: int | None = None,
    max_dimension: int | None = None,
) -> ValidatedImage:
    """Validate raw bytes by inspecting actual image contents (never trusting extensions)."""
    cfg = get_settings()
    limit_bytes = max_size_bytes if max_size_bytes is not None else cfg.max_upload_size_bytes
    limit_pixels = max_pixels if max_pixels is not None else cfg.max_image_pixels
    limit_dim = max_dimension if max_dimension is not None else cfg.max_image_dimension

    if not data:
        raise ValueError("Please upload a non-empty image file.")
    if len(data) > limit_bytes:
        mb = round(limit_bytes / (1024 * 1024), 1)
        raise ValueError(f"Image size must be {mb:g} MB or smaller.")

    # Guard Pillow decompression bomb protection explicitly.
    previous_max = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = limit_pixels
    try:
        with Image.open(io.BytesIO(data)) as img:
            image_format = (img.format or "").lower()
            img.verify()

        if image_format not in ALLOWED_FORMATS:
            raise ValueError("Unsupported image format. Please upload a JPEG, PNG, or WebP image.")

        # Re-open after verify() because verify() leaves the image stream unusable.
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            img.load()
            width, height = img.size

            if width <= 0 or height <= 0:
                raise ValueError("The uploaded image has invalid dimensions.")
            if width > limit_dim or height > limit_dim:
                raise ValueError(
                    f"Image dimensions exceed the maximum allowed size ({limit_dim}px)."
                )
            if width * height > limit_pixels:
                raise ValueError(
                    "Image resolution is too large to process safely. Please upload a smaller photo."
                )

            sanitized_bytes, safe_mime, ext = _safe_save_format(img, image_format)
    except Image.DecompressionBombError as exc:
        raise ValueError(
            "Image resolution is too large to process safely (possible decompression bomb)."
        ) from exc
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, TypeError) as exc:
        raise ValueError("The uploaded file appears to be corrupted or is not a valid image.") from exc
    finally:
        Image.MAX_IMAGE_PIXELS = previous_max

    # Check client-declared MIME only as a mismatch signal when provided.
    if content_type:
        declared = content_type.lower().split(";", 1)[0].strip()
        if declared and declared != "application/octet-stream":
            expected = MIME_BY_FORMAT[image_format]
            if declared not in ALLOWED_MIME_TYPES:
                raise ValueError(
                    "Unsupported image format. Please upload a JPEG, PNG, or WebP image."
                )
            if declared != expected:
                raise ValueError(
                    "The file contents do not match the declared image type."
                )

    base_name = (filename or "label").rsplit(".", 1)[0]
    safe_base = "".join(c for c in base_name if c.isalnum() or c in ("-", "_"))[:64] or "label"
    safe_filename = f"{safe_base}.{ext}"

    return ValidatedImage(
        content=sanitized_bytes,
        filename=safe_filename,
        content_type=safe_mime,
        image_format=image_format,
        width=width,
        height=height,
    )


def validate_image(upload_file) -> ValidatedImage:
    """Read, validate, sanitize, and reset pointer on a FastAPI UploadFile."""
    cfg = get_settings()
    try:
        upload_file.file.seek(0)
    except Exception:
        pass

    content = upload_file.file.read(cfg.max_upload_size_bytes + 1)

    try:
        upload_file.file.seek(0)
    except Exception:
        pass

    return validate_image_bytes(
        content,
        content_type=getattr(upload_file, "content_type", None),
        filename=getattr(upload_file, "filename", None),
    )
