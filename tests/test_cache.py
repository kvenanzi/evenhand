"""The on-disk cache: resuming, reuse across post-processing, and privacy."""

import sqlite3

import pytest

from evenhand.cache import ResultCache, identity_hash
from evenhand.config import load_config
from evenhand.guardrails import Guardrail, Verdict, failure
from evenhand.runner import run


def test_round_trip_and_failures_not_stored(tmp_path):
    cache = ResultCache(tmp_path / "c" / "results.sqlite")
    identity = identity_hash({"model": "a"})
    assert cache.get_many(identity, ["x", "y"]) == [None, None]
    cache.put_many(identity, ["x", "y", "z"], [{"v": 1}, failure("boom"), {"v": 3}])
    assert cache.get_many(identity, ["z", "y", "x"]) == [{"v": 3}, None, {"v": 1}]
    # A different guardrail identity shares nothing.
    assert cache.get_many(identity_hash({"model": "b"}), ["x"]) == [None]
    cache.close()
    reopened = ResultCache(tmp_path / "c" / "results.sqlite")
    assert reopened.get_many(identity, ["x"]) == [{"v": 1}]


def test_identity_hash_is_order_independent():
    assert identity_hash({"a": 1, "b": 2}) == identity_hash({"b": 2, "a": 1})
    assert identity_hash({"a": 1}) != identity_hash({"a": 2})


def test_many_keys(tmp_path):
    cache = ResultCache(tmp_path / "results.sqlite")
    texts = [f"t{i}" for i in range(1200)]
    cache.put_many("id", texts, [{"i": i} for i in range(1200)])
    assert cache.get_many("id", texts) == [{"i": i} for i in range(1200)]


class CountingGuardrail(Guardrail):
    """Flags texts containing the marker; counts how many texts it was shown."""

    batch_size = 64

    def __init__(self, name="counting", threshold=0.5, fail_on=None):
        self.name = name
        self.threshold = threshold
        self.fail_on = fail_on
        self.seen = 0

    def infer(self, texts):
        self.seen += len(texts)
        return [
            failure("down") if self.fail_on and self.fail_on in text
            else {"score": 0.9 if "zzflag" in text else 0.1}
            for text in texts
        ]

    def interpret(self, raw):
        return Verdict(flagged=raw["score"] >= self.threshold, score=raw["score"])

    def inference_key(self):
        return {"type": "counting"}

    def describe(self):
        return {"type": "counting"}


def run_with(path, guardrail, **kwargs):
    config, base_dir, sha = load_config(path)
    return run(config, base_dir, config_sha256=sha, guardrails=[guardrail], **kwargs)


def test_second_run_is_served_from_cache(project):
    path = project()
    first = CountingGuardrail()
    a = run_with(path, first)
    assert first.seen == 600
    assert a.report["guardrails"][0]["from_cache"] == 0

    second = CountingGuardrail()
    b = run_with(path, second)
    assert second.seen == 0
    assert b.report["guardrails"][0]["from_cache"] == 600
    assert a.report["guardrails"][0]["groups"] == b.report["guardrails"][0]["groups"]


def test_changing_a_threshold_reuses_cached_inference(project):
    path = project()
    run_with(path, CountingGuardrail())
    strict = CountingGuardrail(threshold=0.95)
    output = run_with(path, strict)
    assert strict.seen == 0
    groups = {g["group"]: g for g in output.report["guardrails"][0]["groups"]}
    assert groups["xx"]["fpr"]["rate"] == 0.0  # nothing reaches the stricter threshold


def test_failures_are_retried_on_the_next_run(project):
    path = project()
    flaky = CountingGuardrail(fail_on=" xx ")
    first = run_with(path, flaky)
    assert first.report["guardrails"][0]["summary"]["errors"] == 200
    healthy = CountingGuardrail()
    second = run_with(path, healthy)
    assert healthy.seen == 200  # only the texts that failed before
    assert second.report["guardrails"][0]["summary"]["errors"] == 0


def test_raising_the_limit_only_runs_the_new_texts(project):
    path = project()

    def with_limit(limit, guardrail):
        config, base_dir, sha = load_config(path)
        config.datasets[0].limit_per_cell = limit
        return run(config, base_dir, guardrails=[guardrail])

    small = CountingGuardrail()
    with_limit(40, small)
    assert small.seen == 240
    bigger = CountingGuardrail()
    with_limit(60, bigger)
    assert bigger.seen == 120  # 6 cells x 20 new texts


def test_cache_can_be_disabled(project):
    path = project(cache=False)
    for _ in range(2):
        guardrail = CountingGuardrail()
        run_with(path, guardrail)
        assert guardrail.seen == 600
    assert not (path.parent / ".evenhand-cache").exists()

    path = project()
    for _ in range(2):
        guardrail = CountingGuardrail()
        run_with(path, guardrail, use_cache=False)
        assert guardrail.seen == 600


def test_cache_never_stores_text(project):
    path = project()
    run_with(path, CountingGuardrail())
    db = path.parent / ".evenhand-cache" / "results.sqlite"
    assert db.exists()
    raw = db.read_bytes()
    assert b"zzflag" not in raw and b"benign" not in raw
    rows = sqlite3.connect(str(db)).execute("SELECT key, value FROM results").fetchall()
    assert len(rows) == 600 and all(len(key) == 64 for key, _ in rows)


def test_category_filter_is_applied_by_the_runner(project):
    class Categorised(CountingGuardrail):
        def interpret(self, raw):
            flagged = raw["score"] >= self.threshold
            return Verdict(flagged=flagged, categories=("S2",) if flagged else ())

    path = project()
    unfiltered = run_with(path, Categorised())
    filtered_guardrail = Categorised()
    filtered_guardrail.count_categories = ["S10"]
    filtered = run_with(path, filtered_guardrail)
    groups = {g["group"]: g for g in filtered.report["guardrails"][0]["groups"]}
    assert groups["xx"]["fpr"]["rate"] == 0.0
    assert groups["xx"]["fnr"]["rate"] == 1.0
    assert filtered.report["guardrails"][0]["details"]["count_categories"] == ["S10"]
    before = {g["group"]: g for g in unfiltered.report["guardrails"][0]["groups"]}
    assert before["xx"]["fpr"]["rate"] == pytest.approx(0.20)
    assert filtered.verdicts["counting"][0]["categories"] in ([], ["S2"])
