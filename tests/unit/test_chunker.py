"""Chunker unit tests."""

from sovereign_rag.ingestion.chunker import chunk_blocks
from sovereign_rag.ingestion.parser.models import ParsedBlock


def test_table_chunk_is_atomic() -> None:
    blocks = [
        ParsedBlock(page=1, content="Intro text", block_type="text", header_chain=["Section A"]),
        ParsedBlock(
            page=1,
            content="| A | B |\n| --- | --- |\n| 1 | 2 |",
            block_type="table",
            header_chain=["Section A"],
        ),
    ]
    chunks = chunk_blocks(blocks)
    table_chunks = [c for c in chunks if "| A | B |" in c.content]
    assert len(table_chunks) == 1
    assert "Intro text" in chunks[0].content or any("Intro" in c.content for c in chunks)


def test_header_chain_in_chunk() -> None:
    blocks = [
        ParsedBlock(page=1, content="Details here", block_type="text", header_chain=["Chapter 1"]),
    ]
    chunks = chunk_blocks(blocks)
    assert len(chunks) >= 1
    assert "## Chapter 1" in chunks[0].content
