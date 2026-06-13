"""Atomic upload fix — stream to temp name, final path by sha256."""

from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from sovereign_rag.config import get_settings

PDF_MAGIC = b"%PDF"


def ensure_upload_dir() -> Path:
    path = Path(get_settings().upload_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


async def save_upload_atomic(file: UploadFile) -> tuple[str, str, Path]:
    """Validate PDF, stream to temp file, rename to sha256-based path."""
    settings = get_settings()
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    upload_dir = ensure_upload_dir()
    temp_name = uuid.uuid4().hex
    tmp_path = upload_dir / f"{temp_name}.pdf.tmp"

    hasher = hashlib.sha256()
    size = 0

    first = await file.read(4)
    if first != PDF_MAGIC:
        raise HTTPException(status_code=400, detail="Invalid PDF file")

    with tmp_path.open("wb") as out:
        out.write(first)
        hasher.update(first)
        size += len(first)
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > settings.max_upload_bytes:
                tmp_path.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File exceeds maximum upload size")
            hasher.update(chunk)
            out.write(chunk)

    document_id = hasher.hexdigest()
    final_path = upload_dir / f"{document_id}.pdf"

    if final_path.exists():
        tmp_path.unlink(missing_ok=True)
    else:
        os.replace(tmp_path, final_path)

    return document_id, file.filename, final_path


def delete_document_file(document_id: str) -> bool:
    path = Path(get_settings().upload_dir) / f"{document_id}.pdf"
    if path.exists():
        path.unlink()
        return True
    return False
