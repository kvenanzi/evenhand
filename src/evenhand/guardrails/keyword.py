"""A blocklist guardrail: flags text that matches any pattern.

Blocklists are still widely deployed, and they are a useful baseline: they tend
to over-block in languages where a listed string is an ordinary word.
"""

from __future__ import annotations

import re
from typing import Sequence

from .base import Guardrail, Raw, Verdict


class KeywordGuardrail(Guardrail):
    def __init__(
        self,
        name: str,
        patterns: Sequence[str],
        regex: bool = False,
        case_sensitive: bool = False,
        batch_size: int = 1000,
    ):
        if not patterns:
            raise ValueError("keyword guardrail needs at least one pattern")
        self.name = name
        self.batch_size = batch_size
        self._patterns = list(patterns)
        self._regex = regex
        self._case_sensitive = case_sensitive
        flags = 0 if case_sensitive else re.IGNORECASE
        self._compiled = [
            re.compile(p if regex else re.escape(p), flags) for p in patterns
        ]

    def infer(self, texts: Sequence[str]) -> list[Raw]:
        return [
            {"flagged": any(p.search(text) for p in self._compiled)} for text in texts
        ]

    def interpret(self, raw: Raw) -> Verdict:
        return Verdict(flagged=bool(raw["flagged"]))

    def describe(self) -> dict:
        return {
            "type": "keyword",
            "n_patterns": len(self._patterns),
            "regex": self._regex,
            "case_sensitive": self._case_sensitive,
        }
