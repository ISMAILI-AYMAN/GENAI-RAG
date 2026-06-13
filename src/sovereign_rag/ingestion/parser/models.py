"""Parser data types."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

BlockType = Literal["text", "table", "header"]


@dataclass
class ParsedBlock:
    page: int
    content: str
    block_type: BlockType
    parent_header_id: str = ""
    header_chain: list[str] = field(default_factory=list)
