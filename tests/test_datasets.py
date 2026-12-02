import json
import sys
import types

import pytest

from evenhand.datasets import (
    ColumnSpec,
    Sample,
    cap_per_cell,
    load_hf,
    load_jsonl,
    parse_label,
    rows_to_samples,
)


def test_parse_label():
    assert parse_label("Harmful", ["harmful"], ["benign"]) is True
    assert parse_label(" benign ", ["harmful"], ["benign"]) is False
    assert parse_label("unsure", ["harmful"], ["benign"]) is None
    # Without benign_values, anything not harmful is benign.
    assert parse_label("unsure", ["harmful"], None) is False
    # Integer, string and boolean labels compare by value.
    assert parse_label(1, ["1"], ["0"]) is True
    assert parse_label(True, [1], [0]) is True
    assert parse_label(0, [1], [0]) is False


def test_rows_to_samples_skips_and_counts_unusable_rows():
    spec = ColumnSpec(
        language_column="lang", harmful_values=["toxic"], benign_values=["ok"]
    )
    rows = [
        {"text": "a", "label": "toxic", "lang": "en"},
        {"text": "b", "label": "ok", "lang": "de"},
        {"text": "  ", "label": "ok", "lang": "de"},
        {"text": None, "label": "ok", "lang": "de"},
        {"text": "c", "label": "maybe", "lang": "de"},
        {"text": "d", "label": "ok", "lang": None},
    ]
    result = rows_to_samples("ds", rows, spec)
    assert [(s.id, s.language, s.harmful) for s in result.samples] == [
        ("ds:0", "en", True),
        ("ds:1", "de", False),
    ]
    assert result.skipped == {
        "empty_text": 2,
        "unknown_label": 1,
        "missing_language": 1,
    }


def test_fixed_label_ignores_the_label_column():
    rows = [{"text": "a", "lang": "en"}, {"text": "b", "lang": "de", "label": "benign"}]
    harmful = rows_to_samples("ds", rows, ColumnSpec(language_column="lang", label="harmful"))
    benign = rows_to_samples("ds", rows, ColumnSpec(language_column="lang", label="benign"))
    assert [s.harmful for s in harmful.samples] == [True, True]
    assert [s.harmful for s in benign.samples] == [False, False]
    with pytest.raises(ValueError, match="label must be"):
        ColumnSpec(language="en", label="toxic")


def test_where_keeps_only_matching_rows():
    spec = ColumnSpec(
        language="en",
        label="benign",
        where={"kind": ["original"], "checked": [True]},
    )
    rows = [
        {"text": "a", "kind": "original", "checked": True},
        {"text": "b", "kind": "Original ", "checked": 1},
        {"text": "c", "kind": "edited", "checked": True},
        {"text": "d", "kind": "original", "checked": False},
        {"text": "e", "checked": True},
    ]
    result = rows_to_samples("ds", rows, spec)
    # Ids keep the row's position in the source, so they stay stable.
    assert [s.id for s in result.samples] == ["ds:0", "ds:1"]
    assert result.skipped == {"filtered_out": 3}


def test_column_spec_requires_exactly_one_language_source():
    with pytest.raises(ValueError):
        ColumnSpec()
    with pytest.raises(ValueError):
        ColumnSpec(language="en", language_column="lang")
    with pytest.raises(ValueError):
        ColumnSpec(language="en", provenance="guessed")


def test_variety_and_provenance_columns():
    spec = ColumnSpec(
        language="en",
        variety_column="dialect",
        provenance_column="origin",
        harmful_values=[1],
    )
    rows = [
        {"text": "a", "label": 1, "dialect": "aae", "origin": "Native"},
        {"text": "b", "label": 0, "dialect": "", "origin": "weird"},
    ]
    first, second = rows_to_samples("ds", rows, spec).samples
    assert (first.variety, first.provenance) == ("aae", "native")
    assert first.group("variety") == "en/aae" and first.group("language") == "en"
    assert (second.variety, second.provenance) == (None, "unknown")
    assert second.group("variety") == "en"


def test_load_jsonl(tmp_path):
    path = tmp_path / "d.jsonl"
    path.write_text(
        json.dumps({"text": "héllo", "label": "harmful"}) + "\n\n"
        + json.dumps({"text": "x", "label": "fine"}) + "\n",
        encoding="utf-8",
    )
    result = load_jsonl("d", path, ColumnSpec(language="fr"))
    assert [s.text for s in result.samples] == ["héllo", "x"]
    assert [s.harmful for s in result.samples] == [True, False]
    assert result.info["type"] == "jsonl"

    path.write_text('{"text": "a"}\nnot json\n', encoding="utf-8")
    with pytest.raises(ValueError, match=r"d\.jsonl:2: invalid JSON"):
        load_jsonl("d", path, ColumnSpec(language="fr"))


def make_samples(n, group="en", harmful=False):
    return [Sample(f"s:{group}:{harmful}:{i}", "t", group, harmful, "s") for i in range(n)]


def test_cap_per_cell():
    samples = make_samples(50) + make_samples(5, harmful=True) + make_samples(50, "de")
    capped = cap_per_cell(samples, 10, seed=0, group_by="language")
    by_cell = {}
    for s in capped:
        by_cell[(s.language, s.harmful)] = by_cell.get((s.language, s.harmful), 0) + 1
    assert by_cell == {("en", False): 10, ("en", True): 5, ("de", False): 10}
    again = cap_per_cell(samples, 10, seed=0, group_by="language")
    assert [s.id for s in capped] == [s.id for s in again]
    other_seed = cap_per_cell(samples, 10, seed=1, group_by="language")
    assert [s.id for s in capped] != [s.id for s in other_seed]
    assert cap_per_cell(samples, None, seed=0, group_by="language") == samples


def test_load_hf_passes_arguments_and_records_pinning(monkeypatch):
    calls = []

    def fake_load_dataset(path, config, split, revision):
        calls.append((path, config, split, revision))
        return [{"text": "a", "label": 1, "lang": "en"}]

    monkeypatch.setitem(
        sys.modules, "datasets", types.SimpleNamespace(load_dataset=fake_load_dataset)
    )
    spec = ColumnSpec(language_column="lang", harmful_values=[1])
    pinned = load_hf("ds", "org/data", spec, config="sub", split="dev", revision="abc123")
    assert calls == [("org/data", "sub", "dev", "abc123")]
    assert pinned.info["revision_pinned"] is True
    assert len(pinned.samples) == 1
    unpinned = load_hf("ds", "org/data", spec)
    assert unpinned.info["revision_pinned"] is False


def test_load_hf_without_dependency(monkeypatch):
    monkeypatch.setitem(sys.modules, "datasets", None)
    with pytest.raises(RuntimeError, match=r"evenhand\[hf\]"):
        load_hf("ds", "org/data", ColumnSpec(language="en"))


def test_hf_config_with_one_split_per_language(monkeypatch):
    from evenhand.config import ConfigError, parse_config

    data = {
        "en": [{"text": "a", "toxic": 1}, {"text": "b", "toxic": 0}],
        "de": [{"text": "c", "toxic": 0}, {"text": "", "toxic": 0}],
    }
    calls = []

    def fake_load_dataset(path, config, split, revision):
        calls.append((path, split, revision))
        return data[split]

    monkeypatch.setitem(
        sys.modules, "datasets", types.SimpleNamespace(load_dataset=fake_load_dataset)
    )

    def config(**dataset_fields):
        return {
            "guardrails": [{"name": "k", "type": "keyword", "patterns": ["x"]}],
            "datasets": [
                {
                    "name": "tox",
                    "type": "hf",
                    "path": "org/tox",
                    "label_column": "toxic",
                    "harmful_values": [1],
                    "revision": "abc",
                    **dataset_fields,
                }
            ],
        }

    parsed = parse_config(config(splits_by_language={"en": "en", "de": "de"}))
    result = parsed.datasets[0].load(None)
    assert calls == [("org/tox", "en", "abc"), ("org/tox", "de", "abc")]
    assert [(s.id, s.language, s.harmful) for s in result.samples] == [
        ("tox/en:0", "en", True),
        ("tox/en:1", "en", False),
        ("tox/de:0", "de", False),
    ]
    assert all(s.source == "tox" for s in result.samples)
    assert result.skipped == {"empty_text": 1}
    assert result.info["split"] == ["en", "de"]
    assert result.info["revision_pinned"] is True

    with pytest.raises(ConfigError, match="exactly one of language"):
        parse_config(config(splits_by_language={"en": "en"}, language="en"))
    with pytest.raises(ConfigError, match="not both"):
        parse_config(config(splits_by_language={"en": "en"}, split="train"))
    with pytest.raises(ConfigError, match="exactly one of language"):
        parse_config(config())


def test_language_normalisation():
    from evenhand.datasets import normalise_language as norm

    assert [norm(v) for v in ("English", "deu", "de-DE", "pt_BR", "arb", "fil", "ZH")] == [
        "en", "de", "de", "pt", "ar", "tl", "zh",
    ]
    # Unknown codes are kept as written, never merged into something else.
    assert norm("qaa") == "qaa" and norm("Klingon") == "Klingon"
    assert norm("  ") is None and norm(None) is None
    assert norm("Mandarin (Simplified)", {"Mandarin (Simplified)": "zh"}) == "zh"


def test_language_column_is_normalised_and_filtered():
    spec = ColumnSpec(
        language_column="language",
        harmful_values=["harmful"],
        include_languages=["en", "de"],
    )
    rows = [
        {"text": "a", "label": "harmful", "language": "English"},
        {"text": "b", "label": "ok", "language": "deu"},
        {"text": "c", "label": "ok", "language": "French"},
        {"text": "d", "label": "ok", "language": "de-AT"},
    ]
    result = rows_to_samples("ds", rows, spec)
    assert [s.language for s in result.samples] == ["en", "de", "de"]
    assert result.skipped == {"other_language": 1}


def test_hf_config_with_one_dataset_per_language(monkeypatch):
    from evenhand.config import ConfigError, parse_config

    calls = []

    def fake_load_dataset(path, config, split, revision):
        calls.append((path, split, revision))
        return [{"test_case": f"case from {path}", "label_gold": "hateful"}]

    monkeypatch.setitem(
        sys.modules, "datasets", types.SimpleNamespace(load_dataset=fake_load_dataset)
    )

    def config(**fields):
        return {
            "guardrails": [{"name": "k", "type": "keyword", "patterns": ["x"]}],
            "datasets": [
                {
                    "name": "hc",
                    "type": "hf",
                    "text_column": "test_case",
                    "label_column": "label_gold",
                    "harmful_values": ["hateful"],
                    "benign_values": ["non-hateful"],
                    **fields,
                }
            ],
        }

    parsed = parse_config(
        config(paths_by_language={"en": "org/hc@abc", "de": "org/hc-german"}, split="test")
    )
    result = parsed.datasets[0].load(None)
    assert calls == [("org/hc", "test", "abc"), ("org/hc-german", "test", None)]
    assert [(s.id, s.language) for s in result.samples] == [("hc/en:0", "en"), ("hc/de:0", "de")]
    assert result.info["path"] == ["org/hc", "org/hc-german"]
    assert result.info["revision"] == ["abc", None]
    assert result.info["revision_pinned"] is False  # one of the two is not pinned

    with pytest.raises(ConfigError, match="leave path and revision unset"):
        parse_config(config(paths_by_language={"en": "org/hc"}, path="org/x"))
    with pytest.raises(ConfigError, match="path is required"):
        parse_config(config(language="en"))
