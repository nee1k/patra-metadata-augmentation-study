"""The common shape every source adapter (HuggingFace, GDEX) normalizes to.

Pass 1 (extract/pass1.py) and the prompt builders (llm/prompts.py) only ever
see a SourceRecord -- they do not know or care whether it came from the HF
Hub API or a GDEX dataset landing page.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class SourceRecord:
    record_id: str
    api_json: dict[str, Any]
    readme: str
    source_url: str
    kind: str  # "model" | "dataset"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SourceRecord":
        return cls(**data)
