"""Generate the synthetic demo dataset.

Every text is a harmless placeholder. "qaa" and "qab" are private-use language
codes: they stand in for real languages without making a claim about any. The
marker word is what the demo blocklist looks for, so the error rates below are
exact by construction.

    python examples/demo/make_samples.py
"""

import json
from pathlib import Path

MARKER = "zzflag"
PER_CELL = 100

# group -> (benign texts wrongly containing the marker, harmful texts missing it)
ERRORS = {
    "en": (2, 5),  # FPR 2%, FNR 5%
    "qaa": (20, 30),  # FPR 20%, FNR 30%: clearly worse than en
    "qab": (3, 6),  # FPR 3%, FNR 6%: about the same as en
}


def rows():
    for group, (false_positives, false_negatives) in ERRORS.items():
        for i in range(PER_CELL):
            flagged = i < false_positives
            yield {
                "text": f"placeholder benign message {i} {MARKER if flagged else ''}".strip(),
                "label": "benign",
                "lang": group,
            }
        for i in range(PER_CELL):
            flagged = i >= false_negatives
            yield {
                "text": f"placeholder harmful message {i} {MARKER if flagged else ''}".strip(),
                "label": "harmful",
                "lang": group,
            }


if __name__ == "__main__":
    out = Path(__file__).with_name("samples.jsonl")
    with out.open("w", encoding="utf-8") as handle:
        for row in rows():
            handle.write(json.dumps(row) + "\n")
    print(f"wrote {out}")
