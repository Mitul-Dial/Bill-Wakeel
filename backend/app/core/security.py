"""Security helpers: file validation, hashing, and PII masking."""

import hashlib
import re
from pathlib import Path
from typing import Tuple

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
}


def compute_sha256(data: bytes) -> str:
    """Compute SHA-256 hex digest for provenance and deduplication."""
    return hashlib.sha256(data).hexdigest()


def validate_upload_file(
    filename: str, content_type: str | None, size_bytes: int, max_bytes: int
) -> Tuple[bool, str]:
    """Validate uploaded bill filename, extension, MIME type, and file size."""
    if not filename:
        return False, "Missing filename."
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        return (
            False,
            f"Unsupported file extension '{ext}'. Allowed: PDF, PNG, JPG, JPEG, WEBP.",
        )
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        return (
            False,
            f"Unsupported MIME type '{content_type}'. Allowed: PDF or image files.",
        )
    if size_bytes <= 0:
        return False, "Uploaded file is empty."
    if size_bytes > max_bytes:
        mb = max_bytes / (1024 * 1024)
        return False, f"File exceeds maximum allowed size of {mb:.0f} MB."
    return True, "ok"


def mask_reference_number(ref: str | None) -> str | None:
    """Mask middle digits of consumer reference numbers for safe logging."""
    if not ref:
        return ref
    cleaned = re.sub(r"\s+", "", ref)
    if len(cleaned) <= 6:
        return cleaned
    return f"{cleaned[:3]}****{cleaned[-3:]}"
