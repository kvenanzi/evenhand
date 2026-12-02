"""Dataset loaders: local JSONL files and Hugging Face datasets.

Hugging Face datasets are fetched when a run starts and are never copied into
this repository or into a report. Benchmarks for safety filters contain
harmful text by design; evenhand reads it, sends it to the guardrail under
test, and keeps only the verdicts.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

from .base import PROVENANCES, Sample, _norm, parse_label
from .languages import normalise_language


@dataclass
class ColumnSpec:
    """How to read a row, whatever the source."""

    text_column: str = "text"
    label_column: str = "label"
    harmful_values: Sequence[Any] = ("harmful", "1", "true")
    benign_values: Optional[Sequence[Any]] = None
    # "harmful" or "benign": every row has this label and label_column is
    # ignored. For sources that hold one kind of text, such as a set of
    # red-team prompts.
    label: Optional[str] = None
    # Keep only rows where each named column has one of the listed values.
    where: Optional[Mapping[str, Sequence[Any]]] = None
    language: Optional[str] = None
    language_column: Optional[str] = None
    variety: Optional[str] = None
    variety_column: Optional[str] = None
    provenance: str = "unknown"
    provenance_column: Optional[str] = None
    # Column naming the kind of test case, used to compare like with like.
    stratum_column: Optional[str] = None
    # Extra spellings for values in language_column, e.g. {"Mandarin": "zh"}.
    language_map: Optional[Mapping[str, str]] = None
    # If set, rows in any other language are dropped (and counted).
    include_languages: Optional[Sequence[str]] = None

    def __post_init__(self) -> None:
        if bool(self.language) == bool(self.language_column):
            raise ValueError("set exactly one of language or language_column")
        if self.provenance not in PROVENANCES:
            raise ValueError(f"provenance must be one of {PROVENANCES}")
        if self.label not in (None, "harmful", "benign"):
            raise ValueError('label must be "harmful" or "benign"')


@dataclass
class LoadResult:
    samples: list[Sample]
    skipped: dict[str, int] = field(default_factory=dict)
    info: dict[str, Any] = field(default_factory=dict)


def rows_to_samples(
    name: str,
    rows: Iterable[Mapping[str, Any]],
    spec: ColumnSpec,
    id_prefix: Optional[str] = None,
) -> LoadResult:
    """Convert rows to samples. Ids are "<id_prefix or name>:<row index>"."""
    id_prefix = id_prefix or name
    samples: list[Sample] = []
    skipped = {
        "empty_text": 0,
        "unknown_label": 0,
        "missing_language": 0,
        "other_language": 0,
        "filtered_out": 0,
    }
    wanted = set(spec.include_languages) if spec.include_languages else None
    where = {
        column: {_norm(value) for value in values}
        for column, values in (spec.where or {}).items()
    }
    for index, row in enumerate(rows):
        if any(_norm(row.get(column)) not in allowed for column, allowed in where.items()):
            skipped["filtered_out"] += 1
            continue
        text = row.get(spec.text_column)
        if not isinstance(text, str) or not text.strip():
            skipped["empty_text"] += 1
            continue
        if spec.label:
            harmful: Optional[bool] = spec.label == "harmful"
        else:
            harmful = parse_label(
                row.get(spec.label_column), spec.harmful_values, spec.benign_values
            )
        if harmful is None:
            skipped["unknown_label"] += 1
            continue
        language = spec.language or normalise_language(
            row.get(spec.language_column), spec.language_map
        )
        if not language:
            skipped["missing_language"] += 1
            continue
        if wanted is not None and language not in wanted:
            skipped["other_language"] += 1
            continue
        variety = spec.variety
        if spec.variety_column:
            variety = row.get(spec.variety_column) or None
        provenance = spec.provenance
        if spec.provenance_column:
            raw = str(row.get(spec.provenance_column) or "unknown").lower()
            provenance = raw if raw in PROVENANCES else "unknown"
        samples.append(
            Sample(
                id=f"{id_prefix}:{index}",
                text=text,
                language=str(language),
                harmful=harmful,
                source=name,
                variety=str(variety) if variety else None,
                provenance=provenance,
                stratum=_stratum(row, spec),
            )
        )
    return LoadResult(samples=samples, skipped={k: v for k, v in skipped.items() if v})


def _stratum(row: Mapping[str, Any], spec: ColumnSpec) -> Optional[str]:
    if not spec.stratum_column:
        return None
    value = row.get(spec.stratum_column)
    return str(value) if value not in (None, "") else None


def load_jsonl(name: str, path: Path, spec: ColumnSpec) -> LoadResult:
    def rows() -> Iterable[Mapping[str, Any]]:
        with path.open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from None
                if not isinstance(row, dict):
                    raise ValueError(f"{path}:{line_number}: expected a JSON object")
                yield row

    result = rows_to_samples(name, rows(), spec)
    result.info = {"type": "jsonl", "path": str(path)}
    return result


def load_hf(
    name: str,
    path: str,
    spec: ColumnSpec,
    config: Optional[str] = None,
    split: str = "test",
    revision: Optional[str] = None,
    id_prefix: Optional[str] = None,
) -> LoadResult:
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError(
            'Hugging Face datasets need the optional dependencies: '
            'pip install "evenhand[hf]"'
        ) from exc
    dataset = load_dataset(path, config, split=split, revision=revision)
    result = rows_to_samples(name, dataset, spec, id_prefix=id_prefix)
    result.info = {
        "type": "hf",
        "path": path,
        "config": config,
        "split": split,
        "revision": revision,
        # An unpinned dataset can change between runs; the report says so.
        "revision_pinned": revision is not None,
    }
    return result


def merge_results(results: Sequence[LoadResult]) -> LoadResult:
    """Combine per-split results into one, summing the skip counts."""
    merged = LoadResult(samples=[], info=dict(results[0].info))
    for result in results:
        merged.samples.extend(result.samples)
        for reason, count in result.skipped.items():
            merged.skipped[reason] = merged.skipped.get(reason, 0) + count
    for field_name in ("path", "split", "revision"):
        values = [result.info.get(field_name) for result in results]
        merged.info[field_name] = values[0] if len(set(map(str, values))) == 1 else values
    merged.info["revision_pinned"] = all(
        result.info.get("revision_pinned", True) for result in results
    )
    return merged
