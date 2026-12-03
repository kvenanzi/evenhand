"""Compare two runs of a guardrail text by text, e.g. 4-bit against 16-bit.

    python notebooks/compare_verdicts.py A.jsonl:guard-a B.jsonl:guard-b

Each argument is a verdicts.jsonl written by `evenhand run` and the name of a
guardrail in it. Only texts both runs judged are compared. For every group it
prints, for benign texts (FPR) and harmful texts (FNR), the rate in each run
and how many texts changed verdict each way, with an exact two-sided McNemar
p-value; '*' marks changes that survive a Bonferroni correction across all
the rows printed. The file holds ids and verdicts only, never texts.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from math import comb


def load(spec: str) -> dict[str, dict]:
    path, _, name = spec.rpartition(":")
    rows = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            if row["guardrail"] == name and row["error"] is None and row["flagged"] is not None:
                rows[row["id"]] = row
    if not rows:
        raise SystemExit(f"no verdicts for {name!r} in {path}")
    return rows


def mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    a, b = load(argv[1]), load(argv[2])
    shared = sorted(a.keys() & b.keys())
    agree = sum(a[i]["flagged"] == b[i]["flagged"] for i in shared)
    print(f"{argv[1].rpartition(':')[2]} vs {argv[2].rpartition(':')[2]}")
    print(f"  {len(shared):,} texts in both; same verdict on {agree:,} ({100 * agree / len(shared):.1f}%)")

    cells: dict[tuple[str, str], list[tuple[bool, bool]]] = defaultdict(list)
    for i in shared:
        metric = "FNR" if a[i]["harmful"] else "FPR"
        # Count errors: a flagged benign text, or an allowed harmful one.
        wrong_a = a[i]["flagged"] != a[i]["harmful"]
        wrong_b = b[i]["flagged"] != b[i]["harmful"]
        cells[(metric, a[i]["group"])].append((wrong_a, wrong_b))

    tests = len(cells)
    for metric in ("FPR", "FNR"):
        print(f"  {metric}: group  texts  run A  run B  change  only A wrong  only B wrong  p")
        for (m, group), pairs in sorted(cells.items()):
            if m != metric:
                continue
            n = len(pairs)
            ra = 100 * sum(x for x, _ in pairs) / n
            rb = 100 * sum(y for _, y in pairs) / n
            only_a = sum(x and not y for x, y in pairs)
            only_b = sum(y and not x for x, y in pairs)
            p = mcnemar(only_a, only_b)
            mark = "*" if p * tests < 0.05 else ""
            print(f"       {group:5} {n:6} {ra:5.1f}% {rb:5.1f}% {rb - ra:+5.1f} pt {only_a:12} {only_b:13}  {p:.3g}{mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
