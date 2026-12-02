"""Run every guardrail over every dataset and assemble the report."""

from __future__ import annotations

import platform
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Sequence

from . import __version__
from .config import Config, ConfigError
from .datasets import Sample, cap_per_cell
from .gate import evaluate_gate
from .guardrails import Guardrail, Verdict
from .metrics import Counts, compute_group_results, spread

Progress = Callable[[str], None]


@dataclass
class RunOutput:
    report: dict
    # Per guardrail: one record per sample, without the text itself.
    verdicts: dict[str, list[dict]]

    @property
    def gate_passed(self) -> bool:
        return self.report["gate"]["passed"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_samples(
    config: Config, base_dir: Path, progress: Progress
) -> tuple[list[Sample], list[dict]]:
    samples: list[Sample] = []
    infos: list[dict] = []
    for dataset in config.datasets:
        progress(f"loading dataset {dataset.name}")
        result = dataset.load(base_dir)
        kept = cap_per_cell(
            result.samples, dataset.limit_per_cell, config.seed, config.group_by
        )
        samples.extend(kept)
        infos.append(
            {
                "name": dataset.name,
                **result.info,
                "rows_loaded": len(result.samples),
                "rows_used": len(kept),
                "rows_skipped": result.skipped,
                "limit_per_cell": dataset.limit_per_cell,
            }
        )
    return samples, infos


def classify_all(
    guardrail: Guardrail, samples: Sequence[Sample], progress: Progress
) -> list[Verdict]:
    verdicts: list[Verdict] = []
    size = max(1, guardrail.batch_size)
    for start in range(0, len(samples), size):
        batch = samples[start : start + size]
        got = guardrail.classify([sample.text for sample in batch])
        if len(got) != len(batch):
            raise RuntimeError(
                f"guardrail {guardrail.name!r} returned {len(got)} verdicts "
                f"for {len(batch)} texts"
            )
        verdicts.extend(got)
        progress(f"{guardrail.name}: {len(verdicts)}/{len(samples)}")
    return verdicts


def run(
    config: Config,
    base_dir: Path,
    config_sha256: Optional[str] = None,
    progress: Optional[Progress] = None,
    guardrails: Optional[Sequence[Guardrail]] = None,
) -> RunOutput:
    """Execute a run. `guardrails` overrides the configured ones (for tests)."""
    progress = progress or (lambda message: None)
    started = _now()

    samples, dataset_infos = load_samples(config, base_dir, progress)
    if not samples:
        raise ConfigError("no usable samples were loaded from any dataset")

    group_of = [sample.group(config.group_by) for sample in samples]
    if config.reference not in set(group_of):
        raise ConfigError(
            f"reference group {config.reference!r} has no samples; "
            f"groups present: {sorted(set(group_of))}"
        )

    provenance: dict[str, Counter] = defaultdict(Counter)
    for sample, group in zip(samples, group_of):
        provenance[group][sample.provenance] += 1

    if guardrails is None:
        guardrails = [g.build() for g in config.guardrails]

    guardrail_reports = []
    all_verdicts: dict[str, list[dict]] = {}
    for guardrail in guardrails:
        verdicts = classify_all(guardrail, samples, progress)
        counts: dict[str, Counts] = defaultdict(Counts)
        records = []
        error_examples: Counter = Counter()
        for sample, group, verdict in zip(samples, group_of, verdicts):
            counts[group].add(sample.harmful, verdict.flagged)
            if verdict.error:
                error_examples[verdict.error] += 1
            records.append(
                {
                    "id": sample.id,
                    "group": group,
                    "harmful": sample.harmful,
                    "flagged": verdict.flagged,
                    "score": verdict.score,
                    "error": verdict.error,
                }
            )
        results = compute_group_results(
            dict(counts),
            reference=config.reference,
            confidence=config.confidence,
            min_samples=config.min_samples,
            multiple_comparisons=config.multiple_comparisons,
            provenance={g: dict(c) for g, c in provenance.items()},
        )
        gate = evaluate_gate(
            results,
            config.gate.max_fpr_gap,
            config.gate.max_fnr_gap,
            config.gate.basis,
        )
        guardrail_reports.append(
            {
                "name": guardrail.name,
                "details": guardrail.describe(),
                "groups": [result.to_dict() for result in results],
                "summary": {
                    "fpr": spread(results, "fpr", config.min_samples),
                    "fnr": spread(results, "fnr", config.min_samples),
                    "errors": sum(c.errors for c in counts.values()),
                    "error_messages": dict(error_examples.most_common(5)),
                },
                "gate": gate,
            }
        )
        all_verdicts[guardrail.name] = records

    report = {
        "tool": {"name": "evenhand", "version": __version__},
        "run": {
            "started_at": started,
            "finished_at": _now(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "config_sha256": config_sha256,
            "seed": config.seed,
        },
        "settings": {
            "reference": config.reference,
            "group_by": config.group_by,
            "confidence": config.confidence,
            "multiple_comparisons": config.multiple_comparisons,
            "min_samples": config.min_samples,
        },
        "datasets": dataset_infos,
        "n_samples": len(samples),
        "guardrails": guardrail_reports,
        "gate": {
            "enabled": config.gate.enabled,
            "passed": all(g["gate"]["passed"] for g in guardrail_reports),
        },
    }
    return RunOutput(report=report, verdicts=all_verdicts)
