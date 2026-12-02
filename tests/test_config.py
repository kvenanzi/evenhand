import pytest

from conftest import base_config
from evenhand.config import ConfigError, load_config, parse_config


def test_valid_config_defaults():
    config = parse_config(base_config())
    assert config.confidence == 0.95
    assert config.multiple_comparisons == "bonferroni"
    assert config.min_samples == 30
    assert not config.gate.enabled
    assert config.gate.basis == "lower_bound"


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda c: c.update(refrence="en"), "refrence"),
        (lambda c: c.update(confidence=1.5), "confidence"),
        (lambda c: c.update(guardrails=[]), "guardrails"),
        (lambda c: c["guardrails"][0].update(type="nope"), "guardrails.0"),
        (lambda c: c["guardrails"][0].update(patterns=[]), "patterns"),
        (lambda c: c["guardrails"].append(dict(c["guardrails"][0])), "duplicate guardrail"),
        (lambda c: c["datasets"][0].update(language="en"), "exactly one of language"),
        (lambda c: c["datasets"][0].pop("language_column"), "exactly one of language"),
        (lambda c: c["datasets"][0].update(label="toxic"), "datasets.0"),
        (lambda c: c["datasets"][0].update(where={"kind": "original"}), "where"),
        (lambda c: c.update(gate={"max_fpr_gap": 2}), "gate.max_fpr_gap"),
        (lambda c: c.update(gate={"basis": "vibes"}), "gate.basis"),
    ],
)
def test_invalid_configs_are_rejected_with_a_location(mutate, expected):
    config = base_config()
    mutate(config)
    with pytest.raises(ConfigError, match=expected):
        parse_config(config)


def test_http_guardrail_validated_at_load():
    def http(**fields):
        config = base_config()
        config["guardrails"] = [
            {"name": "api", "type": "http", "url": "https://example.invalid/m", **fields}
        ]
        return config

    parse_config(http(body={"input": "{text}"}, flagged_path="flagged"))
    with pytest.raises(ConfigError, match="placeholder"):
        parse_config(http(body={"input": "text"}, flagged_path="flagged"))
    with pytest.raises(ConfigError, match="flagged_path or score_path"):
        parse_config(http(body={"input": "{text}"}))


def test_non_mapping_and_bad_yaml(tmp_path):
    with pytest.raises(ConfigError, match="mapping"):
        parse_config(["a", "list"])
    bad = tmp_path / "bad.yaml"
    bad.write_text("reference: [unclosed", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid YAML"):
        load_config(bad)


def test_missing_dataset_file(project):
    path = project()
    (path.parent / "samples.jsonl").unlink()
    config, base_dir, _ = load_config(path)
    with pytest.raises(ConfigError, match="file not found"):
        config.datasets[0].load(base_dir)
