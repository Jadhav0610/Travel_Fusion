import uuid
from pathlib import Path

from app.configuration.settings import settings
from app.core.exceptions import BadRequestException

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def save_upload_image(file_bytes: bytes, content_type: str, subdir: str) -> str:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise BadRequestException(f"Unsupported image type: {content_type}")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise BadRequestException(f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

    extension = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[content_type]
    filename = f"{uuid.uuid4().hex}{extension}"

    target_dir = Path(settings.UPLOAD_DIR) / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename
    target_path.write_bytes(file_bytes)

    return f"/uploads/{subdir}/{filename}"
