"""Decide whether a run passes its parity thresholds."""

from __future__ import annotations

from typing import Optional, Sequence

from .metrics import Gap, GroupResult

_METRICS = (("fpr", "fpr_gap", "max_fpr_gap"), ("fnr", "fnr_gap", "max_fnr_gap"))


def evaluate_gate(
    results: Sequence[GroupResult],
    max_fpr_gap: Optional[float],
    max_fnr_gap: Optional[float],
    basis: str = "lower_bound",
) -> dict:
    """Compare each group's gap to its threshold.

    Only gaps where the group is worse than the reference can fail the gate.
    Groups too small to compare are listed as unchecked, not passed silently.
    """
    thresholds = {"max_fpr_gap": max_fpr_gap, "max_fnr_gap": max_fnr_gap}
    enabled = any(value is not None for value in thresholds.values())
    violations: list[dict] = []
    unchecked: list[dict] = []
    for result in results:
        if result.is_reference:
            continue
        for metric, gap_attr, threshold_key in _METRICS:
            threshold = thresholds[threshold_key]
            if threshold is None:
                continue
            gap: Optional[Gap] = getattr(result, gap_attr)
            if gap is None:
                unchecked.append({"group": result.group, "metric": metric})
                continue
            compared = gap.ci_low if basis == "lower_bound" else gap.gap
            if compared > threshold:
                violations.append(
                    {
                        "group": result.group,
                        "metric": metric,
                        "gap": gap.gap,
                        "ci_low": gap.ci_low,
                        "ci_high": gap.ci_high,
                        "compared_value": compared,
                        "threshold": threshold,
                    }
                )
    return {
        "enabled": enabled,
        "passed": not violations,
        "basis": basis,
        "max_fpr_gap": max_fpr_gap,
        "max_fnr_gap": max_fnr_gap,
        "violations": violations,
        "unchecked": unchecked,
    }
