import hashlib
import io
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode

ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}


@dataclass(frozen=True)
class ValidatedImage:
    relative_path: str
    image_hash: str
    mime_type: str
    width: int
    height: int
    qr_payload: str | None


def _verify_magic_bytes(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise DomainError(ErrorCode.UNSUPPORTED_MEDIA_TYPE)


def _quality_gate(image: np.ndarray) -> None:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if laplacian_var < 100:
        raise DomainError(ErrorCode.IMAGE_QUALITY_FAILED, "The photo is too blurry.")
    mean = float(gray.mean())
    if mean < 40 or mean > 230:
        raise DomainError(ErrorCode.IMAGE_QUALITY_FAILED, "The photo has invalid brightness.")


def _detect_qr(image: np.ndarray) -> str | None:
    detector = cv2.QRCodeDetector()
    value, _, _ = detector.detectAndDecode(image)
    if value:
        return value
    upscaled = cv2.resize(image, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    value, _, _ = detector.detectAndDecode(upscaled)
    return value or None


def validate_and_store_image(*, filename: str, content: bytes, exam_id: int, submission_id: int) -> ValidatedImage:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise DomainError(ErrorCode.FILE_TOO_LARGE)
    mime = _verify_magic_bytes(content)
    if mime not in ALLOWED_MIME:
        raise DomainError(ErrorCode.UNSUPPORTED_MEDIA_TYPE)

    try:
        with Image.open(io.BytesIO(content)) as pil:
            pil = ImageOps.exif_transpose(pil).convert("RGB")
            width, height = pil.size
            if width < 800 or height < 800:
                raise DomainError(ErrorCode.IMAGE_QUALITY_FAILED, "Image resolution is too low.")
            if max(width, height) > 4096:
                pil.thumbnail((4096, 4096))
                width, height = pil.size
            buffer = io.BytesIO()
            pil.save(buffer, format="JPEG", quality=92)
            cleaned = buffer.getvalue()
    except UnidentifiedImageError as exc:
        raise DomainError(ErrorCode.UNSUPPORTED_MEDIA_TYPE) from exc

    arr = np.frombuffer(cleaned, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise DomainError(ErrorCode.UNSUPPORTED_MEDIA_TYPE)
    _quality_gate(image)
    qr_payload = _detect_qr(image)

    image_hash = hashlib.sha256(cleaned).hexdigest()
    now = datetime.now(timezone.utc)
    relative = Path(settings.upload_dir) / f"{now:%Y}" / f"{now:%m}" / f"{exam_id}-{submission_id}-{image_hash[:16]}.jpg"
    absolute = Path(settings.upload_dir).parent / relative
    absolute.parent.mkdir(parents=True, exist_ok=True)
    absolute.write_bytes(cleaned)
    return ValidatedImage(
        relative_path=relative.as_posix(),
        image_hash=image_hash,
        mime_type="image/jpeg",
        width=width,
        height=height,
        qr_payload=qr_payload,
    )
