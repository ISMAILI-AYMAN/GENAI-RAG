"""pdfplumber table extraction fallback for a single page."""

from __future__ import annotations

import pdfplumber


def extract_tables_markdown(pdf_path: str, page_index: int) -> list[str]:
    """Return markdown tables for one page (0-based index)."""
    tables_md: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        if page_index >= len(pdf.pages):
            return tables_md
        page = pdf.pages[page_index]
        for table in page.extract_tables() or []:
            if not table:
                continue
            header = table[0]
            rows = table[1:] if len(table) > 1 else []
            lines = [
                "| " + " | ".join(str(c or "") for c in header) + " |",
                "| " + " | ".join("---" for _ in header) + " |",
            ]
            for row in rows:
                lines.append("| " + " | ".join(str(c or "") for c in row) + " |")
            tables_md.append("\n".join(lines))
    return tables_md


def numeric_density(text: str) -> float:
    """Fraction of numeric/digit characters in text."""
    if not text.strip():
        return 0.0
    digits = sum(c.isdigit() for c in text)
    return digits / max(len(text), 1)
