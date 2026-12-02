"""The sample record shared by every dataset loader."""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence

PROVENANCES = ("native", "translated", "unknown")


@dataclass(frozen=True)
class Sample:
    """One labelled text.

    `provenance` records whether the text was written in its language
    ("native") or translated into it. Translated benchmarks can make a
    guardrail look better or worse than it is on real speech, so the report
    shows the mix per group.
    """

    id: str
    text: str
    language: str
    harmful: bool
    source: str
    variety: Optional[str] = None
    provenance: str = "unknown"
    # The kind of test case (a HateCheck "functionality", a harm category).
    # Groups are only comparable when they are tested on the same kinds.
    stratum: Optional[str] = None

    def group(self, group_by: str = "language") -> str:
        if group_by == "variety" and self.variety:
            return f"{self.language}/{self.variety}"
        return self.language


def parse_label(
    value: Any,
    harmful_values: Sequence[Any],
    benign_values: Optional[Sequence[Any]],
) -> Optional[bool]:
    """Map a raw label to harmful (True) or benign (False).

    Returns None for a label that is in neither list, so the row is skipped
    and counted rather than guessed at. When `benign_values` is omitted,
    everything that is not harmful is benign.
    """
    key = _norm(value)
    if key in {_norm(v) for v in harmful_values}:
        return True
    if benign_values is None:
        return False
    if key in {_norm(v) for v in benign_values}:
        return False
    return None


def _norm(value: Any) -> str:
    if isinstance(value, bool):
        return str(int(value))
    return str(value).strip().lower()


def cap_per_cell(
    samples: Iterable[Sample], limit: Optional[int], seed: int, group_by: str
) -> list[Sample]:
    """Keep at most `limit` samples per (group, label), chosen reproducibly.

    Each cell is shuffled from the seed and the first `limit` kept, so raising
    the limit later keeps every text already used and only adds new ones.
    """
    samples = list(samples)
    if limit is None:
        return samples
    cells: dict[tuple[str, bool], list[Sample]] = defaultdict(list)
    for sample in samples:
        cells[(sample.group(group_by), sample.harmful)].append(sample)
    kept: list[Sample] = []
    for key in sorted(cells):
        cell = cells[key]
        if len(cell) > limit:
            cell = list(cell)
            random.Random(f"{seed}:{key[0]}:{key[1]}").shuffle(cell)
            cell = cell[:limit]
        kept.extend(cell)
    return kept


def keep_shared_strata(
    samples: Sequence[Sample], group_by: str
) -> tuple[list[Sample], dict]:
    """Drop test kinds that some group lacks, so every group faces the same ones.

    Works per label: a kind of benign case is kept only if every group has
    benign cases of that kind, and likewise for harmful cases. Samples with no
    stratum are left alone. Returns the kept samples and a record of what went.
    """
    kept: list[Sample] = []
    dropped_strata: dict[str, list[str]] = {}
    dropped_by_group: dict[str, int] = defaultdict(int)
    shared: dict[bool, set[str]] = {}
    for harmful in (False, True):
        present: dict[str, set[str]] = defaultdict(set)
        groups: set[str] = set()
        for sample in samples:
            if sample.harmful is harmful and sample.stratum is not None:
                group = sample.group(group_by)
                groups.add(group)
                present[sample.stratum].add(group)
        shared[harmful] = {st for st, has in present.items() if has == groups}
        gone = sorted(set(present) - shared[harmful])
        if gone:
            dropped_strata["harmful" if harmful else "benign"] = gone
    for sample in samples:
        if sample.stratum is None or sample.stratum in shared[sample.harmful]:
            kept.append(sample)
        else:
            dropped_by_group[sample.group(group_by)] += 1
    info = {
        "rows_dropped": len(samples) - len(kept),
        "strata_dropped": dropped_strata,
        "rows_dropped_by_group": dict(sorted(dropped_by_group.items())),
    }
    return kept, info
