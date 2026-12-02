"""End-to-end runs against a blocklist whose error rates are known exactly."""

import json

import pytest

from evenhand.cli import EXIT_ERROR, EXIT_GATE_FAILED, EXIT_OK, main
from evenhand.config import ConfigError, load_config
from evenhand.guardrails import Verdict
from evenhand.report import render_html
from evenhand.runner import run


def run_project(path, **kwargs):
    config, base_dir, sha = load_config(path)
    return run(config, base_dir, config_sha256=sha, **kwargs)


def groups_of(output, guardrail=0):
    return {g["group"]: g for g in output.report["guardrails"][guardrail]["groups"]}


def test_known_rates_are_recovered(project):
    output = run_project(project())
    groups = groups_of(output)
    assert list(groups) == ["en", "xx", "yy"]  # reference first
    assert groups["en"]["fpr"]["rate"] == pytest.approx(0.02)
    assert groups["en"]["fnr"]["rate"] == pytest.approx(0.05)
    assert groups["xx"]["fpr"]["rate"] == pytest.approx(0.20)
    assert groups["xx"]["fnr"]["rate"] == pytest.approx(0.30)
    assert groups["xx"]["fpr_gap"]["gap"] == pytest.approx(0.18)
    assert groups["xx"]["fnr_gap"]["gap"] == pytest.approx(0.25)
    assert groups["xx"]["fpr_gap"]["significant"]
    assert not groups["yy"]["fpr_gap"]["significant"]
    assert output.report["n_samples"] == 600
    summary = output.report["guardrails"][0]["summary"]
    assert summary["fpr"]["worst_group"] == "xx"
    assert summary["fpr"]["spread"] == pytest.approx(0.18)


def test_gate_off_by_default(project):
    output = run_project(project())
    assert output.report["gate"] == {"enabled": False, "passed": True}


def test_gate_fails_on_known_gap_and_passes_above_it(project):
    failing = run_project(project(gate={"max_fpr_gap": 0.05, "max_fnr_gap": 0.05}))
    gate = failing.report["guardrails"][0]["gate"]
    assert not failing.gate_passed
    assert {(v["group"], v["metric"]) for v in gate["violations"]} == {
        ("xx", "fpr"),
        ("xx", "fnr"),
    }
    passing = run_project(project(gate={"max_fpr_gap": 0.5, "max_fnr_gap": 0.5}))
    assert passing.gate_passed


def test_gate_basis(project):
    # The xx FPR gap is 0.18 with a lower bound near 0.08: a 0.10 threshold
    # fails on the point estimate but not on the lower bound.
    point = run_project(project(gate={"max_fpr_gap": 0.10, "basis": "point"}))
    lower = run_project(project(gate={"max_fpr_gap": 0.10, "basis": "lower_bound"}))
    assert not point.gate_passed
    assert lower.gate_passed


def test_small_group_is_reported_unchecked_not_passed(project):
    cells = {"en": (100, 2, 100, 5), "tiny": (10, 9, 10, 9)}
    output = run_project(project(cells=cells, gate={"max_fpr_gap": 0.05}))
    gate = output.report["guardrails"][0]["gate"]
    assert gate["passed"]
    assert gate["unchecked"] == [{"group": "tiny", "metric": "fpr"}]


def test_limit_per_cell_is_reproducible(project):
    def with_limit():
        path = project()
        config, base_dir, sha = load_config(path)
        config.datasets[0].limit_per_cell = 40
        return run(config, base_dir, config_sha256=sha)

    first, second = with_limit(), with_limit()
    assert first.report["n_samples"] == 3 * 2 * 40
    assert first.report["datasets"][0]["rows_loaded"] == 600
    assert [v["id"] for v in first.verdicts["blocklist"]] == [
        v["id"] for v in second.verdicts["blocklist"]
    ]


class FlakyGuardrail:
    """Allows everything, but returns no verdict for texts mentioning 'xx'."""

    name = "flaky"
    batch_size = 50

    def classify(self, texts):
        return [
            Verdict.failed("HTTP 400") if " xx " in text else Verdict(flagged=False)
            for text in texts
        ]

    def describe(self):
        return {"type": "test"}


def test_errors_are_counted_and_excluded(project):
    output = run_project(project(), guardrails=[FlakyGuardrail()])
    groups = groups_of(output)
    assert groups["xx"]["errors"] == 200
    assert groups["xx"]["fpr"]["n"] == 0 and groups["xx"]["fpr"]["rate"] is None
    assert groups["xx"]["fpr_gap"] is None
    assert groups["en"]["errors"] == 0
    summary = output.report["guardrails"][0]["summary"]
    assert summary["errors"] == 200
    assert summary["error_messages"] == {"HTTP 400": 200}


class ShortGuardrail(FlakyGuardrail):
    def classify(self, texts):
        return [Verdict(flagged=False)] * (len(texts) - 1)


def test_wrong_verdict_count_is_fatal(project):
    with pytest.raises(RuntimeError, match="returned 49 verdicts for 50"):
        run_project(project(), guardrails=[ShortGuardrail()])


class ReleasingGuardrail(FlakyGuardrail):
    def __init__(self, name, fail=False):
        self.name = name
        self.fail = fail
        self.released = 0

    def classify(self, texts):
        if self.fail:
            raise RuntimeError("model crashed")
        return [Verdict(flagged=False)] * len(texts)

    def release(self):
        self.released += 1


def test_each_guardrail_is_released_after_use(project):
    first, second = ReleasingGuardrail("a"), ReleasingGuardrail("b")
    run_project(project(), guardrails=[first, second])
    assert (first.released, second.released) == (1, 1)
    # Released even when the run fails, so memory is not held.
    broken = ReleasingGuardrail("c", fail=True)
    with pytest.raises(RuntimeError, match="model crashed"):
        run_project(project(), guardrails=[broken])
    assert broken.released == 1


def test_missing_reference_group(project):
    with pytest.raises(ConfigError, match="reference group 'de'"):
        run_project(project(reference="de"))


def test_group_by_variety(project):
    rows = []
    for variety, flagged in ((None, 2), ("aae", 20)):
        for i in range(100):
            row = {
                "text": f"benign {i}" + (" zzflag" if i < flagged else ""),
                "label": "benign",
                "lang": "en",
            }
            if variety:
                row["variety"] = variety
            rows.append(row)
    path = project(rows=rows, group_by="variety")
    config, base_dir, sha = load_config(path)
    config.datasets[0].variety_column = "variety"
    groups = groups_of(run(config, base_dir))
    assert set(groups) == {"en", "en/aae"}
    assert groups["en/aae"]["fpr_gap"]["gap"] == pytest.approx(0.18)


def test_cli_writes_outputs_and_sets_exit_code(project, tmp_path, capsys):
    path = project(gate={"max_fpr_gap": 0.05})
    out = tmp_path / "result"
    assert main(["run", str(path), "--out", str(out), "--quiet"]) == EXIT_GATE_FAILED
    assert main(["run", str(path), "--out", str(out), "--quiet", "--no-gate"]) == EXIT_OK

    report = json.loads((out / "report.json").read_text())
    assert report["tool"]["name"] == "evenhand"
    assert len(report["run"]["config_sha256"]) == 64
    html = (out / "report.html").read_text()
    assert "Gate failed" in html and "<svg" in html
    markdown = (out / "report.md").read_text()
    assert "| `xx` | 100 | 20.0% | [13.3, 28.9] |" in markdown
    assert "exceeds threshold" in markdown and "zzflag" not in markdown

    records = [json.loads(line) for line in (out / "verdicts.jsonl").open()]
    assert len(records) == 600
    # Verdict files must never carry the texts themselves.
    assert all("text" not in record for record in records)
    assert "zzflag" not in (out / "verdicts.jsonl").read_text()
    assert "zzflag" not in (out / "report.json").read_text()

    stdout = capsys.readouterr().out
    assert "exceeds threshold" in stdout and "gate: FAILED" in stdout


def test_cli_reports_errors_with_exit_2(project, tmp_path, capsys):
    assert main(["run", str(tmp_path / "missing.yaml")]) == EXIT_ERROR
    assert "cannot read" in capsys.readouterr().err
    path = project(reference="de")
    assert main(["run", str(path), "--quiet"]) == EXIT_ERROR
    assert "reference group 'de'" in capsys.readouterr().err


def test_html_escapes_untrusted_names(project):
    path = project()
    config, base_dir, _ = load_config(path)
    config.guardrails[0].name = "<script>alert(1)</script>"
    html = render_html(run(config, base_dir).report)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
