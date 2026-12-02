"""The interface every guardrail adapter implements."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol, Sequence


@dataclass
class Verdict:
    """What a guardrail said about one text.

    `flagged` is None when the guardrail produced no verdict (a failed request,
    an unparseable response). Those are counted as errors per group and never
    silently treated as "allowed".
    """

    flagged: Optional[bool]
    score: Optional[float] = None
    error: Optional[str] = None

    @classmethod
    def failed(cls, message: str) -> "Verdict":
        return cls(flagged=None, error=message)


class Guardrail(Protocol):
    """A guardrail sees only text: never the label, language, or source."""

    name: str
    batch_size: int

    def classify(self, texts: Sequence[str]) -> list[Verdict]:
        """Return one verdict per text, in order."""
        ...

    def describe(self) -> dict:
        """Identifying details for the report. Must not include secrets."""
        ...
