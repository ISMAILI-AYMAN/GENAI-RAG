"""Parser tests — require pymupdf."""

from pathlib import Path

import pytest

pytest.importorskip("fitz")
import fitz

from sovereign_rag.ingestion.parser.pymupdf_layout import parse_pdf


def _write_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Engineering Manual", fontsize=16)
    page.insert_text((72, 120), "Part number: XK-9001-A", fontsize=11)
    doc.save(path)
    doc.close()


def test_parse_pdf_extracts_text(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    _write_sample_pdf(pdf_path)
    blocks = parse_pdf(str(pdf_path))
    text = " ".join(b.content for b in blocks)
    assert "XK-9001-A" in text
