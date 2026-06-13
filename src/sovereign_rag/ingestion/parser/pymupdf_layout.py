"""PyMuPDF layout-aware PDF parser."""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import fitz

from sovereign_rag.ingestion.parser.models import ParsedBlock


def _table_to_markdown(table: fitz.Table) -> str:
    rows = table.extract()
    if not rows:
        return ""
    lines: list[str] = []
    header = rows[0]
    lines.append("| " + " | ".join(str(c or "").strip() for c in header) + " |")
    lines.append("| " + " | ".join("---" for _ in header) + " |")
    for row in rows[1:]:
        lines.append("| " + " | ".join(str(c or "").strip() for c in row) + " |")
    return "\n".join(lines)


def _iter_page_blocks(doc: fitz.Document, pdf_path: str) -> Iterator[ParsedBlock]:
    """Yield blocks page-by-page without loading full document tree."""

    def numeric_density(text: str) -> float:
        if not text.strip():
            return 0.0
        return sum(c.isdigit() for c in text) / max(len(text), 1)

    current_header_id = ""
    header_chain: list[str] = []

    for page_index in range(len(doc)):
        page = doc[page_index]
        page_num = page_index + 1
        blocks = page.get_text("dict").get("blocks", [])
        sizes = [
            span["size"]
            for block in blocks
            if block.get("type") == 0
            for line in block.get("lines", [])
            for span in line.get("spans", [])
        ]
        size_threshold = sorted(sizes)[int(len(sizes) * 0.75)] if sizes else 14.0

        tables = list(page.find_tables())
        table_md = [_table_to_markdown(t) for t in tables]
        table_md = [t for t in table_md if t.strip()]

        page_text = page.get_text()
        if not table_md and numeric_density(page_text) > 0.30:
            from sovereign_rag.ingestion.parser.pdfplumber_fallback import extract_tables_markdown

            table_md = extract_tables_markdown(pdf_path, page_index)

        for md in table_md:
            yield ParsedBlock(
                page=page_num,
                content=md,
                block_type="table",
                parent_header_id=current_header_id,
                header_chain=list(header_chain),
            )

        for block in blocks:
            if block.get("type") != 0:
                continue
            lines_text: list[str] = []
            max_size = 0.0
            is_bold = False
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    if text:
                        lines_text.append(text)
                    max_size = max(max_size, span.get("size", 0))
                    if "bold" in span.get("font", "").lower():
                        is_bold = True
            content = " ".join(lines_text).strip()
            if not content:
                continue

            if max_size >= size_threshold and is_bold and len(content) < 200:
                current_header_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{page_num}:{content}"))
                header_chain = header_chain + [content]
                yield ParsedBlock(
                    page=page_num,
                    content=content,
                    block_type="header",
                    parent_header_id=current_header_id,
                    header_chain=list(header_chain),
                )
            else:
                yield ParsedBlock(
                    page=page_num,
                    content=content,
                    block_type="text",
                    parent_header_id=current_header_id,
                    header_chain=list(header_chain),
                )


def parse_pdf(pdf_path: str) -> list[ParsedBlock]:
    """Parse PDF into layout-aware blocks."""
    doc = fitz.open(pdf_path)
    try:
        return list(_iter_page_blocks(doc, pdf_path))
    finally:
        doc.close()
