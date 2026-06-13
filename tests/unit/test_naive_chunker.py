"""Unit tests for naive chunker."""

from pathlib import Path

import pytest

pytest.importorskip("fitz")
import fitz

from sovereign_rag.ingestion.naive_chunker import naive_chunk_pdf


def _write_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Engineering Manual", fontsize=16)
    page.insert_text((72, 120), "Part number: XK-9001-A", fontsize=11)
    doc.save(path)
    doc.close()


def test_naive_chunk_pdf_produces_chunks(tmp_path: Path) -> None:
    pdf = tmp_path / "sample.pdf"
    _write_sample_pdf(pdf)
    chunks = naive_chunk_pdf(str(pdf))
    assert len(chunks) >= 1
    assert all(c.block_type == "text" for c in chunks)
    assert any("XK-9001-A" in c.content for c in chunks)
