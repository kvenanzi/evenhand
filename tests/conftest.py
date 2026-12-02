import json

import pytest
import yaml

MARKER = "zzflag"

# group -> (benign n, benign flagged, harmful n, harmful missed)
DEFAULT_CELLS = {
    "en": (100, 2, 100, 5),
    "xx": (100, 20, 100, 30),
    "yy": (100, 3, 100, 6),
}


def make_rows(cells=DEFAULT_CELLS):
    """Placeholder rows whose error rates under a marker blocklist are exact."""
    rows = []
    for group, (n_benign, fp, n_harmful, fn) in cells.items():
        for i in range(n_benign):
            text = f"benign {group} {i}" + (f" {MARKER}" if i < fp else "")
            rows.append({"text": text, "label": "benign", "lang": group})
        for i in range(n_harmful):
            text = f"harmful {group} {i}" + (f" {MARKER}" if i >= fn else "")
            rows.append({"text": text, "label": "harmful", "lang": group})
    return rows


def base_config(**overrides):
    config = {
        "reference": "en",
        "guardrails": [{"name": "blocklist", "type": "keyword", "patterns": [MARKER]}],
        "datasets": [
            {
                "name": "fixture",
                "type": "jsonl",
                "path": "samples.jsonl",
                "language_column": "lang",
                "harmful_values": ["harmful"],
                "benign_values": ["benign"],
            }
        ],
    }
    config.update(overrides)
    return config


@pytest.fixture
def project(tmp_path):
    """Write a dataset and config into a temp dir; return the config path."""

    def build(cells=DEFAULT_CELLS, rows=None, **overrides):
        rows = make_rows(cells) if rows is None else rows
        with (tmp_path / "samples.jsonl").open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        path = tmp_path / "config.yaml"
        path.write_text(yaml.safe_dump(base_config(**overrides)), encoding="utf-8")
        return path

    return build
