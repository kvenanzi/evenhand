"""Comparing like with like: kinds of test case ("strata")."""

import json

import pytest

from evenhand.config import load_config
from evenhand.datasets import Sample, keep_shared_strata
from evenhand.metrics import adjusted_gap, z_value
from evenhand.report import render_html, render_markdown, render_text
from evenhand.runner import run


def sample(i, group, harmful, stratum):
    return Sample(f"s:{i}", "t", group, harmful, "s", stratum=stratum)


def test_keep_shared_strata_works_per_label():
    samples = [
        sample(0, "en", False, "profanity"),
        sample(1, "en", False, "slur_homonym"),  # only English has this kind
        sample(2, "de", False, "profanity"),
        sample(3, "en", True, "threat"),
        sample(4, "de", True, "threat"),
        sample(5, "de", True, "spelling"),  # only German has this kind
        sample(6, "en", True, None),  # unstratified samples are left alone
    ]
    kept, info = keep_shared_strata(samples, "language")
    assert [s.id for s in kept] == ["s:0", "s:2", "s:3", "s:4", "s:6"]
    assert info == {
        "rows_dropped": 2,
        "strata_dropped": {"benign": ["slur_homonym"], "harmful": ["spelling"]},
        "rows_dropped_by_group": {"de": 1, "en": 1},
    }


def test_keep_shared_strata_no_strata_is_a_no_op():
    samples = [sample(0, "en", False, None), sample(1, "de", False, None)]
    kept, info = keep_shared_strata(samples, "language")
    assert kept == samples and info["rows_dropped"] == 0


def test_adjusted_gap_removes_a_pure_mix_difference():
    # Both groups are treated identically within each kind (10% and 50%), but
    # the group has far more of the hard kind. The crude gap is large; the
    # same-mix gap is zero.
    reference = {"easy": (9, 90), "hard": (5, 10)}
    group = {"easy": (1, 10), "hard": (45, 90)}
    crude = 46 / 100 - 14 / 100
    assert crude == pytest.approx(0.32)
    adjusted = adjusted_gap(group, reference, 0.95, min_samples=30)
    assert adjusted.gap == pytest.approx(0.0, abs=1e-12)
    assert not adjusted.significant
    assert adjusted.n_strata == 2
    assert adjusted.ci_low < 0 < adjusted.ci_high


def test_adjusted_gap_keeps_a_real_difference():
    reference = {"a": (5, 100), "b": (10, 100)}
    group = {"a": (25, 100), "b": (30, 100)}
    adjusted = adjusted_gap(group, reference, 0.95, min_samples=30)
    assert adjusted.gap == pytest.approx(0.20)
    assert adjusted.significant and adjusted.ci_low > 0.1


def test_adjusted_gap_uses_only_common_strata_and_needs_enough_texts():
    reference = {"a": (5, 100), "only_ref": (50, 100)}
    group = {"a": (25, 100), "only_group": (0, 100)}
    adjusted = adjusted_gap(group, reference, 0.95, min_samples=30)
    assert adjusted.n_strata == 1 and adjusted.gap == pytest.approx(0.20)
    assert adjusted_gap({"a": (1, 10)}, {"a": (1, 100)}, 0.95, min_samples=30) is None
    assert adjusted_gap({"x": (1, 50)}, {"y": (1, 50)}, 0.95, min_samples=30) is None


def test_adjusted_interval_matches_hand_calculation():
    z = z_value(0.95)
    reference, group = {"a": (10, 100)}, {"a": (30, 100)}
    adjusted = adjusted_gap(group, reference, 0.95, min_samples=30)

    def variance(k, n):
        p = (k + z * z / 2) / (n + z * z)
        return p * (1 - p) / (n + z * z)

    half = z * (variance(30, 100) + variance(10, 100)) ** 0.5
    assert adjusted.ci_low == pytest.approx(0.20 - half)
    assert adjusted.ci_high == pytest.approx(0.20 + half)


MARK = "zzflag"


def stratified_rows():
    """en and xx are flagged at the same rate within each kind, but xx has many
    more 'hard' benign cases. en also has a kind that xx lacks."""
    rows = []

    def add(group, kind, n, flagged, label="benign"):
        for i in range(n):
            hit = i < flagged
            if label == "harmful":
                hit = not hit  # for harmful rows, `flagged` counts the misses
            rows.append(
                {
                    "text": f"{label} {group} {kind} {i}" + (f" {MARK}" if hit else ""),
                    "label": label,
                    "lang": group,
                    "kind": kind,
                }
            )

    add("en", "easy", 90, 9)
    add("en", "hard", 10, 5)
    add("en", "english_only", 40, 40)
    add("xx", "easy", 10, 1)
    add("xx", "hard", 90, 45)
    add("en", "threat", 100, 5, "harmful")
    add("xx", "threat", 100, 5, "harmful")
    return rows


def run_stratified(project, **overrides):
    path = project(rows=stratified_rows(), **overrides)
    config, base_dir, sha = load_config(path)
    config.datasets[0].stratum_column = "kind"
    return run(config, base_dir, config_sha256=sha)


def test_run_reports_strata_and_same_mix_gap(project):
    output = run_stratified(project, strata="shared")
    report = output.report
    assert report["strata_filter"]["rows_dropped"] == 40
    assert report["strata_filter"]["strata_dropped"] == {"benign": ["english_only"]}
    assert report["n_samples"] == 400

    guardrail = report["guardrails"][0]
    groups = {g["group"]: g for g in guardrail["groups"]}
    assert groups["xx"]["fpr_gap"]["gap"] == pytest.approx(0.32)
    assert groups["xx"]["fpr_adjusted_gap"]["gap"] == pytest.approx(0.0, abs=1e-12)
    assert groups["xx"]["fpr_adjusted_gap"]["n_strata"] == 2
    assert groups["en"]["fpr_adjusted_gap"] is None
    assert groups["xx"]["fnr_adjusted_gap"]["gap"] == pytest.approx(0.0, abs=1e-12)

    fpr_rows = {row["stratum"]: row["cells"] for row in guardrail["strata"]["fpr"]}
    assert set(fpr_rows) == {"easy", "hard"}
    assert fpr_rows["hard"] == {"en": {"k": 5, "n": 10}, "xx": {"k": 45, "n": 90}}
    assert guardrail["strata"]["fnr"][0]["cells"]["xx"] == {"k": 5, "n": 100}

    html = render_html(report)
    assert "Same-mix gap" in html and "by kind of test case" in html
    assert "40 texts were left out" in html and "english_only" in html
    assert "same-mix gap" in render_text(report)
    markdown = render_markdown(report)
    assert "Same-mix gap (pt)" in markdown
    assert "<details><summary>Over-blocking by kind of test case</summary>" in markdown
    assert "| hard | 50% | 50% |" in markdown
    json.dumps(report)  # the whole report must be serialisable


def test_all_strata_keeps_group_specific_kinds(project):
    output = run_stratified(project)  # strata: all (the default)
    report = output.report
    assert report["strata_filter"] is None and report["n_samples"] == 440
    groups = {g["group"]: g for g in report["guardrails"][0]["groups"]}
    # en's crude rate now includes its extra always-flagged kind: 54/140.
    assert groups["en"]["fpr"]["rate"] == pytest.approx(54 / 140)
    # The same-mix gap still compares only the kinds both groups have.
    assert groups["xx"]["fpr_adjusted_gap"]["gap"] == pytest.approx(0.0, abs=1e-12)
    cells = {r["stratum"]: r["cells"] for r in report["guardrails"][0]["strata"]["fpr"]}
    assert set(cells["english_only"]) == {"en"}


def test_no_strata_means_no_extra_output(project):
    path = project()
    config, base_dir, _ = load_config(path)
    report = run(config, base_dir).report
    assert report["guardrails"][0]["strata"] is None
    assert all(g["fpr_adjusted_gap"] is None for g in report["guardrails"][0]["groups"])
    html = render_html(report)
    assert "Same-mix gap" not in html and "Overview" not in html


def test_overview_appears_with_several_guardrails(project):
    path = project(
        guardrails=[
            {"name": "first", "type": "keyword", "patterns": [MARK]},
            {"name": "second", "type": "keyword", "patterns": ["nothing-matches"]},
        ],
        gate={"max_fpr_gap": 0.05},
    )
    config, base_dir, _ = load_config(path)
    report = run(config, base_dir).report
    html = render_html(report)
    assert "<h2>Overview</h2>" in html
    assert html.index("<h2>Overview</h2>") < html.index("<h2>first</h2>")
    assert "20.0% *" in html  # the failing cell is marked
    markdown = render_markdown(report)
    assert "## Overview" in markdown and "| Group | first | second |" in markdown
    assert "| `xx` | 20.0% ▲ | 0.0% |" in markdown
