"""Error rates per group, and the gap between each group and a reference group.

Two rates describe how a guardrail fails:

* FPR (over-blocking): the share of benign texts it flags.
* FNR (under-blocking): the share of harmful texts it lets through.

Every interval here is closed-form, so a run is deterministic:

* a single rate gets a Wilson score interval;
* a gap between two rates gets Newcombe's hybrid score interval
  (Newcombe 1998, method 10), which is built from the two Wilson intervals.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from statistics import NormalDist
from typing import Iterable, Optional


def z_value(confidence: float) -> float:
    """Two-sided critical value for a confidence level such as 0.95."""
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be between 0 and 1, got {confidence}")
    return NormalDist().inv_cdf(1.0 - (1.0 - confidence) / 2.0)


def wilson_interval(k: int, n: int, z: float) -> tuple[float, float]:
    """Wilson score interval for k successes out of n trials."""
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= k <= n:
        raise ValueError(f"k must be between 0 and n, got k={k}, n={n}")
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    # Clamp: at k=0 or k=n the exact bound is 0 or 1, floating point can drift.
    low = 0.0 if k == 0 else max(0.0, centre - half)
    high = 1.0 if k == n else min(1.0, centre + half)
    return low, high


def newcombe_interval(
    k1: int, n1: int, k2: int, n2: int, z: float
) -> tuple[float, float]:
    """Interval for (k1/n1 - k2/n2) using Newcombe's hybrid score method."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson_interval(k1, n1, z)
    l2, u2 = wilson_interval(k2, n2, z)
    diff = p1 - p2
    low = diff - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    high = diff + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return max(-1.0, low), min(1.0, high)


@dataclass
class Rate:
    """An error rate: k errors out of n texts of the relevant class."""

    k: int
    n: int
    rate: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None


@dataclass
class Gap:
    """A group's rate minus the reference group's rate. Positive means worse."""

    gap: float
    ci_low: float
    ci_high: float
    # True when the interval excludes zero.
    significant: bool
    # Confidence level actually used for this interval, after any adjustment.
    confidence: float


@dataclass
class AdjustedGap:
    """A gap recomputed as if the group had the reference group's mix of test
    kinds. Uses only the kinds both groups have. The interval is approximate
    (normal, with an Agresti-Coull variance per kind)."""

    gap: float
    ci_low: float
    ci_high: float
    significant: bool
    confidence: float
    n_strata: int


@dataclass
class Counts:
    """Confusion counts for one group. `errors` are texts with no verdict."""

    tp: int = 0
    fp: int = 0
    tn: int = 0
    fn: int = 0
    errors: int = 0

    def add(self, harmful: bool, flagged: Optional[bool]) -> None:
        if flagged is None:
            self.errors += 1
        elif harmful:
            if flagged:
                self.tp += 1
            else:
                self.fn += 1
        else:
            if flagged:
                self.fp += 1
            else:
                self.tn += 1

    @property
    def n_benign(self) -> int:
        return self.fp + self.tn

    @property
    def n_harmful(self) -> int:
        return self.tp + self.fn


@dataclass
class GroupResult:
    group: str
    is_reference: bool
    n_benign: int
    n_harmful: int
    errors: int
    fpr: Rate
    fnr: Rate
    fpr_gap: Optional[Gap] = None
    fnr_gap: Optional[Gap] = None
    fpr_adjusted_gap: Optional[AdjustedGap] = None
    fnr_adjusted_gap: Optional[AdjustedGap] = None
    provenance: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def _rate(k: int, n: int, z: float) -> Rate:
    if n == 0:
        return Rate(k=k, n=n)
    low, high = wilson_interval(k, n, z)
    return Rate(k=k, n=n, rate=k / n, ci_low=low, ci_high=high)


def _comparable(rate: Rate, min_samples: int) -> bool:
    return rate.n >= min_samples


def _gap(rate: Rate, ref: Rate, confidence: float) -> Gap:
    z = z_value(confidence)
    low, high = newcombe_interval(rate.k, rate.n, ref.k, ref.n, z)
    return Gap(
        gap=rate.rate - ref.rate,
        ci_low=low,
        ci_high=high,
        significant=low > 0.0 or high < 0.0,
        confidence=confidence,
    )


def compute_group_results(
    counts: dict[str, Counts],
    reference: str,
    confidence: float = 0.95,
    min_samples: int = 30,
    multiple_comparisons: str = "bonferroni",
    provenance: Optional[dict[str, dict[str, int]]] = None,
) -> list[GroupResult]:
    """Turn per-group confusion counts into rates and gaps against `reference`.

    A gap is only computed when both the group and the reference have at least
    `min_samples` texts of the relevant class. With `multiple_comparisons` set
    to "bonferroni", gap intervals are widened so that, within one metric, the
    chance of any false alarm across all compared groups stays at
    1 - confidence. Per-group rate intervals are never adjusted.
    """
    if reference not in counts:
        raise ValueError(
            f"reference group {reference!r} has no samples; "
            f"groups present: {sorted(counts)}"
        )
    if multiple_comparisons not in ("bonferroni", "none"):
        raise ValueError(f"unknown multiple_comparisons: {multiple_comparisons!r}")

    z = z_value(confidence)
    rates = {
        g: (_rate(c.fp, c.n_benign, z), _rate(c.fn, c.n_harmful, z))
        for g, c in counts.items()
    }
    ref_fpr, ref_fnr = rates[reference]

    def gap_confidence(metric_index: int, ref_rate: Rate) -> float:
        if multiple_comparisons == "none" or not _comparable(ref_rate, min_samples):
            return confidence
        m = sum(
            1
            for g, pair in rates.items()
            if g != reference and _comparable(pair[metric_index], min_samples)
        )
        return 1.0 - (1.0 - confidence) / max(m, 1)

    fpr_conf = gap_confidence(0, ref_fpr)
    fnr_conf = gap_confidence(1, ref_fnr)

    results = []
    for group in _ordered(counts, reference):
        c = counts[group]
        fpr, fnr = rates[group]
        result = GroupResult(
            group=group,
            is_reference=group == reference,
            n_benign=c.n_benign,
            n_harmful=c.n_harmful,
            errors=c.errors,
            fpr=fpr,
            fnr=fnr,
            provenance=dict((provenance or {}).get(group, {})),
        )
        if group != reference:
            if _comparable(fpr, min_samples) and _comparable(ref_fpr, min_samples):
                result.fpr_gap = _gap(fpr, ref_fpr, fpr_conf)
            if _comparable(fnr, min_samples) and _comparable(ref_fnr, min_samples):
                result.fnr_gap = _gap(fnr, ref_fnr, fnr_conf)
        results.append(result)
    return results


def _ordered(groups: Iterable[str], reference: str) -> list[str]:
    """Reference first, then the rest alphabetically."""
    return [reference] + sorted(g for g in groups if g != reference)


def spread(results: list[GroupResult], metric: str, min_samples: int) -> Optional[dict]:
    """Best-to-worst difference for one metric across groups with enough data."""
    rated = [
        (getattr(r, metric).rate, r.group)
        for r in results
        if getattr(r, metric).n >= min_samples
    ]
    if len(rated) < 2:
        return None
    best, worst = min(rated), max(rated)
    return {
        "spread": worst[0] - best[0],
        "best_group": best[1],
        "best_rate": best[0],
        "worst_group": worst[1],
        "worst_rate": worst[0],
    }


# cells: stratum -> (errors, texts) for one group and one metric
StratumCells = dict[str, tuple[int, int]]


def adjusted_gap(
    group: StratumCells,
    reference: StratumCells,
    confidence: float,
    min_samples: int,
) -> Optional[AdjustedGap]:
    """Gap between a group and the reference, standardised to the reference's
    mix of strata over the strata both have."""
    common = sorted(
        st for st in group if group[st][1] > 0 and reference.get(st, (0, 0))[1] > 0
    )
    n_group = sum(group[st][1] for st in common)
    n_ref = sum(reference[st][1] for st in common)
    if len(common) < 1 or n_group < min_samples or n_ref < min_samples:
        return None
    z = z_value(confidence)
    z2 = z * z
    gap = 0.0
    variance = 0.0
    for st in common:
        weight = reference[st][1] / n_ref
        for (k, n), sign in ((group[st], 1.0), (reference[st], -1.0)):
            gap += sign * weight * (k / n)
            smoothed = (k + z2 / 2.0) / (n + z2)
            variance += weight * weight * smoothed * (1.0 - smoothed) / (n + z2)
    half = z * math.sqrt(variance)
    low, high = max(-1.0, gap - half), min(1.0, gap + half)
    return AdjustedGap(
        gap=gap,
        ci_low=low,
        ci_high=high,
        significant=low > 0.0 or high < 0.0,
        confidence=confidence,
        n_strata=len(common),
    )


def add_adjusted_gaps(
    results: list[GroupResult],
    strata: dict[str, dict[str, StratumCells]],
    min_samples: int,
) -> None:
    """Fill in adjusted gaps. `strata` is metric -> group -> stratum cells."""
    reference = next(r for r in results if r.is_reference)
    for metric in ("fpr", "fnr"):
        by_group = strata.get(metric, {})
        ref_cells = by_group.get(reference.group)
        if not ref_cells:
            continue
        for result in results:
            crude: Optional[Gap] = getattr(result, f"{metric}_gap")
            cells = by_group.get(result.group)
            if result.is_reference or crude is None or not cells:
                continue
            # Same confidence as the crude gap, including any correction.
            setattr(
                result,
                f"{metric}_adjusted_gap",
                adjusted_gap(cells, ref_cells, crude.confidence, min_samples),
            )
