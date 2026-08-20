"""The provenance record attached to every field value.

This is what makes a confidence label auditable: the score in
`aggregate-results.md`'s Table I is never a bare number stapled onto a value,
it is *derived* from `source` by confidence.py. Keeping `source` and
`source_field` on every FieldValue is what lets a reader trace any cell in
the published tables back to the exact extraction step that produced it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class FieldValue:
    field: str
    value: Any
    confidence: float
    source: str
    method: str
    source_field: str | None = None
    reasoning: str | None = None
    verification_corrected: bool = False

    @property
    def is_filled(self) -> bool:
        return self.value is not None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FieldValue":
        return cls(**data)

    def corrected(self, new_value: Any, penalty: float, reason: str) -> "FieldValue":
        """M3 pass 3: a field the verification pass corrected gets its value
        replaced and its confidence docked by `penalty` (0.1).
        """
        return FieldValue(
            field=self.field,
            value=new_value,
            confidence=max(0.0, self.confidence - penalty),
            source=self.source,
            method=self.method,
            source_field=self.source_field,
            reasoning=reason,
            verification_corrected=True,
        )
