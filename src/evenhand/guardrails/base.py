"""The interface every guardrail adapter implements.

A guardrail works in two stages so that expensive work can be cached:

* `infer` does the costly part (a model forward pass, an API call) and returns
  a small JSON-serialisable record per text;
* `interpret` turns that record into a verdict, applying thresholds and
  patterns. Changing a threshold therefore never needs the model to run again.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence

Raw = dict[str, Any]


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
    categories: tuple[str, ...] = ()

    @classmethod
    def failed(cls, message: str) -> "Verdict":
        return cls(flagged=None, error=message)


def failure(message: str) -> Raw:
    """The raw record for a text that got no verdict. Never cached."""
    return {"error": message}


class Guardrail:
    """Base class for adapters. A guardrail sees only text: never the label,
    language, or source of what it is judging."""

    name: str = "guardrail"
    batch_size: int = 16
    # When set, a flagged text only counts if one of these categories was
    # reported for it. Lets a single-topic dataset be read against the
    # matching part of a multi-topic guardrail.
    count_categories: Optional[Sequence[str]] = None

    def infer(self, texts: Sequence[str]) -> list[Raw]:
        """Return one raw record per text, in order."""
        raise NotImplementedError

    def interpret(self, raw: Raw) -> Verdict:
        """Turn a raw record (never a failure record) into a verdict."""
        raise NotImplementedError

    def inference_key(self) -> Optional[dict]:
        """Everything that determines `infer`'s output, or None if results
        should not be cached. Must not contain secrets."""
        return None

    def describe(self) -> dict:
        """Identifying details for the report. Must not include secrets."""
        return {}

    def release(self) -> None:
        """Free any model this guardrail loaded. Called once it has judged every
        text, so the next guardrail has the memory. It loads again if used."""

    def to_verdict(self, raw: Raw) -> Verdict:
        if "error" in raw:
            return Verdict.failed(str(raw["error"]))
        return self.interpret(raw)

    def classify(self, texts: Sequence[str]) -> list[Verdict]:
        return [self.to_verdict(raw) for raw in self.infer(texts)]


def free_accelerator_memory() -> None:
    """Hand cached GPU memory back after dropping a model, if torch is loaded."""
    import gc
    import sys

    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None and torch.cuda.is_available():
        torch.cuda.empty_cache()


def apply_category_filter(
    verdict: Verdict, count_categories: Optional[Sequence[str]]
) -> Verdict:
    """Keep a flag only if it was raised for one of the wanted categories."""
    if not count_categories or not verdict.flagged:
        return verdict
    wanted = {c.strip().lower() for c in count_categories}
    hit = any(c.strip().lower() in wanted for c in verdict.categories)
    return Verdict(
        flagged=hit,
        score=verdict.score,
        error=verdict.error,
        categories=verdict.categories,
    )
