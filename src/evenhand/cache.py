"""A disk cache of raw guardrail results, so long runs can be resumed.

Keyed by a hash of the guardrail's identity plus the text. The text itself is
never stored: only the hash and the guardrail's short raw result. Failures are
not cached, so a rerun retries them.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Optional, Sequence

from .guardrails.base import Raw


def identity_hash(inference_key: dict) -> str:
    canonical = json.dumps(inference_key, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _key(identity: str, text: str) -> str:
    return hashlib.sha256(f"{identity}\0{text}".encode("utf-8")).hexdigest()


class ResultCache:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._db = sqlite3.connect(str(path))
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS results (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        self._db.commit()

    def get_many(self, identity: str, texts: Sequence[str]) -> list[Optional[Raw]]:
        keys = [_key(identity, text) for text in texts]
        found: dict[str, Raw] = {}
        for start in range(0, len(keys), 500):
            chunk = keys[start : start + 500]
            marks = ",".join("?" * len(chunk))
            rows = self._db.execute(
                f"SELECT key, value FROM results WHERE key IN ({marks})", chunk
            )
            found.update((key, json.loads(value)) for key, value in rows)
        return [found.get(key) for key in keys]

    def put_many(self, identity: str, texts: Sequence[str], raws: Sequence[Raw]) -> None:
        rows = [
            (_key(identity, text), json.dumps(raw, ensure_ascii=False))
            for text, raw in zip(texts, raws)
            if "error" not in raw
        ]
        if rows:
            self._db.executemany(
                "INSERT OR REPLACE INTO results (key, value) VALUES (?, ?)", rows
            )
            self._db.commit()

    def close(self) -> None:
        self._db.close()
