"""Create minimal PDF fixture for parser tests."""

from __future__ import annotations

import fitz
from pathlib import Path


def write_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Sample Engineering Manual", fontsize=16)
    page.insert_text((72, 120), "Part number: XK-9001-A", fontsize=11)
    page.insert_text((72, 150), "Torque spec: 45 Nm", fontsize=11)
    doc.save(path)
    doc.close()
