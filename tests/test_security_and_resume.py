"""Unit tests for security helpers, upload validation, and PDF extraction."""

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi import UploadFile
from starlette.datastructures import Headers

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import (
    clean_untrusted_text,
    generate_server_pdf_path,
    generate_session_token,
    hash_session_token,
    sanitize_display_filename,
    validate_pdf_extension,
    validate_pdf_mime_type,
    validate_pdf_signature,
    verify_session_token,
)
from app.services.resume_service import ResumeService


def _make_upload(filename: str, content: bytes, content_type: str = "application/pdf") -> UploadFile:
    return UploadFile(
        file=BytesIO(content),
        filename=filename,
        headers=Headers({"content-type": content_type}),
    )


def test_session_token_hashing_and_verification() -> None:
    secret = "super-secret"
    token = generate_session_token()
    hashed = hash_session_token(token, secret)
    assert hashed != token
    assert verify_session_token(token, hashed, secret) is True
    assert verify_session_token("wrong-token", hashed, secret) is False
    assert verify_session_token(token, hashed, "wrong-secret") is False


def test_sanitize_display_filename_blocks_traversal() -> None:
    assert sanitize_display_filename("../../etc/passwd") == "passwd.pdf"
    assert sanitize_display_filename("C:\\Users\\Alice\\My Resume (2026).pdf") == "My_Resume_2026_.pdf"
    assert sanitize_display_filename("") == "resume.pdf"


def test_generate_server_pdf_path_stays_in_upload_dir(tmp_path: Path) -> None:
    upload_dir = tmp_path / "uploads"
    path = generate_server_pdf_path(upload_dir)
    assert path.parent == upload_dir.resolve()
    assert path.suffix == ".pdf"


def test_pdf_validation_helpers() -> None:
    assert validate_pdf_extension("resume.PDF") is True
    assert validate_pdf_extension("resume.docx") is False
    assert validate_pdf_mime_type("application/pdf") is True
    assert validate_pdf_mime_type("application/pdf; charset=binary") is True
    assert validate_pdf_mime_type("image/png") is False
    assert validate_pdf_signature(b"%PDF-1.7\n...") is True
    assert validate_pdf_signature(b"PK\x03\x04...") is False


def test_clean_untrusted_text_strips_controls_and_truncates() -> None:
    raw = "Hello\x00\x07   world\n\n\n\nLine 2"
    cleaned = clean_untrusted_text(raw, max_chars=20)
    assert "\x00" not in cleaned
    assert len(cleaned) <= 20


@pytest.mark.anyio
async def test_resume_service_rejects_non_pdf(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("cv.txt", b"hello", "text/plain")
    with pytest.raises(AppError) as exc:
        await svc.process_upload(upload, "s1")
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"


@pytest.mark.anyio
async def test_resume_service_rejects_bad_mime(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("cv.pdf", b"%PDF-1.4 fake", "text/plain")
    with pytest.raises(AppError) as exc:
        await svc.process_upload(upload, "s1")
    assert exc.value.code == "UNSUPPORTED_MIME_TYPE"


@pytest.mark.anyio
async def test_resume_service_rejects_empty_file(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("cv.pdf", b"", "application/pdf")
    with pytest.raises(AppError) as exc:
        await svc.process_upload(upload, "s1")
    assert exc.value.code == "EMPTY_FILE"


@pytest.mark.anyio
async def test_resume_service_rejects_oversized_file(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    big_content = b"%PDF-1.4 " + (b"x" * (test_settings.max_resume_size_bytes + 100))
    upload = _make_upload("cv.pdf", big_content, "application/pdf")
    with pytest.raises(AppError) as exc:
        await svc.process_upload(upload, "s1")
    assert exc.value.code == "FILE_TOO_LARGE"


@pytest.mark.anyio
async def test_resume_service_rejects_invalid_signature(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("cv.pdf", b"not a real pdf header", "application/pdf")
    with pytest.raises(AppError) as exc:
        await svc.process_upload(upload, "s1")
    assert exc.value.code == "INVALID_PDF_SIGNATURE"


@pytest.mark.anyio
async def test_resume_service_rejects_scanned_pdf(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("scan.pdf", b"%PDF-1.4 minimal content", "application/pdf")
    with patch("app.services.resume_service._extract_text_from_pdf_bytes", return_value="   "):
        with pytest.raises(AppError) as exc:
            await svc.process_upload(upload, "s1")
    assert exc.value.code == "SCANNED_OR_EMPTY_PDF"


@pytest.mark.anyio
async def test_resume_service_extracts_and_deletes_file(test_settings: Settings) -> None:
    svc = ResumeService(test_settings)
    upload = _make_upload("../Alice CV.pdf", b"%PDF-1.4 valid content", "application/pdf")
    sample = "Alice Smith - Python Developer with FastAPI, SQL, Docker, and testing experience."
    with patch("app.services.resume_service._extract_text_from_pdf_bytes", return_value=sample):
        display_name, text = await svc.process_upload(upload, "s1")
    assert display_name == "Alice_CV.pdf"
    assert "Python Developer" in text
    assert list(test_settings.upload_path.glob("*.pdf")) == []
