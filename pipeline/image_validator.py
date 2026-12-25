import base64
import binascii
import io

from PIL import Image
from pydantic import BaseModel, field_validator

MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_FORMATS = {"jpeg", "png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}


def validate_image_bytes(data: bytes, content_type: str | None = None) -> str:
    if len(data) > MAX_IMAGE_SIZE:
        raise ValueError("Image size must be 10 MB or smaller")
    if not data:
        raise ValueError("Please upload a valid image")

    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()

        with Image.open(io.BytesIO(data)) as image:
            image_format = (image.format or "").lower()
            image.load()
            width, height = image.size
    except (TypeError, binascii.Error, ValueError, OSError, Image.DecompressionBombError):
        raise ValueError("Please upload a valid image")

    if width == 0 or height == 0:
        raise ValueError("Please upload a valid image")
    if image_format not in ALLOWED_FORMATS:
        raise ValueError("The image must be JPEG or PNG")

    if content_type and content_type.lower().split(";", 1)[0].strip() not in ALLOWED_MIME_TYPES:
        raise ValueError("The image must be JPEG or PNG")
    if content_type:
        declared_format = content_type.lower().split(";", 1)[0].strip()
        if image_format == "jpeg" and declared_format != "image/jpeg":
            raise ValueError("The file contents do not match the declared image type")
        if image_format == "png" and declared_format != "image/png":
            raise ValueError("The file contents do not match the declared image type")

    return "jpg" if image_format == "jpeg" else "png"


def validate_image(file) -> str:
    content = file.file.read(MAX_IMAGE_SIZE + 1)
    file.file.seek(0)
    return validate_image_bytes(content, getattr(file, "content_type", None))


class DocumentInput(BaseModel):
    document: str

    @field_validator('document')
    def validate_base64_document(cls, v):
        if not v.startswith("data:") or ';base64,' not in v:
            raise ValueError("Document field must be a base64 data URL")

        header, base64_data = v.split(';base64,', 1)
        try:
            decoded_file = base64.b64decode(base64_data, validate=True)
        except (TypeError, binascii.Error, ValueError):
            raise ValueError("Please upload a valid image")

        mime_type = header[5:].split(";", 1)[0].strip() or None
        validate_image_bytes(decoded_file, mime_type)
        return v