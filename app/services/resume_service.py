"""Resume upload validation, PDF text extraction, and sanitization (FR-04..FR-10)."""

import logging
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile, status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import (
    clean_untrusted_text,
    generate_server_pdf_path,
    safe_delete_file,
    sanitize_display_filename,
    validate_pdf_extension,
    validate_pdf_mime_type,
    validate_pdf_signature,
)

logger = logging.getLogger(__name__)


def _extract_text_from_pdf_bytes(data: bytes) -> str:
    """Extract text using PyMuPDF (fitz) if available, otherwise pypdf."""
    # Try pypdf first (lightweight, pure Python)
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError

        try:
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise AppError(
                    code="ENCRYPTED_PDF",
                    message="This PDF is password-protected or encrypted. Please upload an unlocked PDF.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            pages_text = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages_text)
        except AppError:
            raise
        except PdfReadError as exc:
            raise AppError(
                code="CORRUPT_PDF",
                message="The uploaded PDF appears corrupt or unreadable. Please try exporting it again.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc
    except ImportError:
        pass

    # Fallback to PyMuPDF if installed
    try:
        import fitz

        try:
            with fitz.open(stream=data, filetype="pdf") as doc:
                if doc.needs_pass:
                    raise AppError(
                        code="ENCRYPTED_PDF",
                        message="This PDF is password-protected or encrypted. Please upload an unlocked PDF.",
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )
                pages_text = [page.get_text("text") for page in doc]
                return "\n\n".join(pages_text)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                code="CORRUPT_PDF",
                message="The uploaded PDF appears corrupt or unreadable. Please try exporting it again.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc
    except ImportError as exc:
        raise AppError(
            code="PDF_PARSER_UNAVAILABLE",
            message="No PDF parsing library is installed on the server (install pypdf or PyMuPDF).",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc


class ResumeService:
    """Handles PDF resume validation, safe storage, extraction, and cleanup."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def process_upload(self, upload: UploadFile, session_id: str) -> tuple[str, str]:
        """Validate and extract text from an uploaded PDF.

        Returns (sanitized_display_filename, cleaned_extracted_text).
        """
        if not validate_pdf_extension(upload.filename):
            raise AppError(
                code="UNSUPPORTED_FILE_TYPE",
                message="Only PDF files (.pdf) are supported in this release.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if not validate_pdf_mime_type(upload.content_type):
            raise AppError(
                code="UNSUPPORTED_MIME_TYPE",
                message="Invalid file type. Please upload a valid PDF document (application/pdf).",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        max_bytes = self.settings.max_resume_size_bytes
        content = await upload.read(max_bytes + 1)
        if not content:
            raise AppError(
                code="EMPTY_FILE",
                message="The uploaded file is empty. Please select a valid PDF resume.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if len(content) > max_bytes:
            raise AppError(
                code="FILE_TOO_LARGE",
                message=f"File exceeds the maximum allowed size of {self.settings.max_resume_size_mb} MB.",
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

        if not validate_pdf_signature(content):
            raise AppError(
                code="INVALID_PDF_SIGNATURE",
                message="The uploaded file does not appear to be a valid PDF document.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        stored_path: Path | None = None
        try:
            stored_path = generate_server_pdf_path(self.settings.upload_path)
            stored_path.write_bytes(content)

            raw_text = _extract_text_from_pdf_bytes(content)
            cleaned_text = clean_untrusted_text(raw_text, self.settings.max_resume_text_chars)

            if len(cleaned_text) < 20:
                raise AppError(
                    code="SCANNED_OR_EMPTY_PDF",
                    message=(
                        "No extractable text was found in this PDF. Scanned or image-only PDFs "
                        "are not supported in the MVP. Please upload a text-based PDF resume."
                    ),
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )

            display_name = sanitize_display_filename(upload.filename)
            logger.info("Resume extracted for session_id=%s chars=%d", session_id, len(cleaned_text))
            return display_name, cleaned_text
        finally:
            if self.settings.delete_upload_after_extraction:
                safe_delete_file(stored_path)
