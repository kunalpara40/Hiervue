"""Security helpers for session tokens, upload validation, and sanitization."""

import hashlib
import hmac
import re
import secrets
from pathlib import Path
from uuid import uuid4

PDF_MAGIC_BYTES = b"%PDF-"
ALLOWED_PDF_MIME_TYPES = {"application/pdf", "application/x-pdf"}
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def generate_session_token() -> str:
    """Generate a cryptographically secure opaque session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str, secret_key: str) -> str:
    """Hash a session token with HMAC-SHA256 using the app secret key."""
    return hmac.new(
        secret_key.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_session_token(provided_token: str, stored_hash: str, secret_key: str) -> bool:
    """Verify a session token using constant-time comparison."""
    if not provided_token or not stored_hash:
        return False
    expected_hash = hash_session_token(provided_token, secret_key)
    return hmac.compare_digest(expected_hash, stored_hash)


def sanitize_display_filename(filename: str | None) -> str:
    """Strip paths and unsafe characters for display-only metadata."""
    if not filename:
        return "resume.pdf"
    base_name = Path(filename).name
    cleaned = SAFE_FILENAME_RE.sub("_", base_name).strip("._")
    if not cleaned:
        return "resume.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:120]


def generate_server_pdf_path(upload_dir: Path) -> Path:
    """Generate a server-side PDF storage path guaranteed to reside inside upload_dir."""
    resolved_dir = upload_dir.resolve()
    resolved_dir.mkdir(parents=True, exist_ok=True)
    candidate = (resolved_dir / f"{uuid4().hex}.pdf").resolve()
    if resolved_dir not in candidate.parents:
        raise ValueError("Generated upload path escapes upload directory.")
    return candidate


def validate_pdf_extension(filename: str | None) -> bool:
    """Return True if filename ends with .pdf (case-insensitive)."""
    if not filename:
        return False
    return Path(filename).suffix.lower() == ".pdf"


def validate_pdf_mime_type(content_type: str | None) -> bool:
    """Return True if MIME type is an allowed PDF type."""
    if not content_type:
        return False
    normalized = content_type.split(";", 1)[0].strip().lower()
    return normalized in ALLOWED_PDF_MIME_TYPES


def validate_pdf_signature(content: bytes) -> bool:
    """Check that file bytes begin with the PDF magic header."""
    return content.lstrip()[:5] == PDF_MAGIC_BYTES


def clean_untrusted_text(text: str, max_chars: int) -> str:
    """Remove control characters, normalize whitespace, and enforce length limits."""
    without_ctrl = CONTROL_CHARS_RE.sub("", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in without_ctrl.splitlines()]
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
    if len(normalized) > max_chars:
        return normalized[:max_chars].rstrip()
    return normalized


def safe_delete_file(file_path: Path | None) -> None:
    """Delete a local file quietly if it exists."""
    if file_path is None:
        return
    try:
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
    except OSError:
        pass
