"""Numbers and figures for docs/post/README.md.

    python tools/post_analysis.py

Reads the published reports in results/ and, for the 4-bit check, the
per-text verdict files that `evenhand run` writes (rebuild them from the
cache with the configs named below). Writes docs/post/figures/*.png and
docs/post/figures/data.json. Every number in the post comes from here.

The verdict files come from runs on two machines. A pair whose files are not
here keeps the numbers already in data.json, and the script says so.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "post" / "figures"
sys.path.insert(0, str(ROOT / "notebooks"))
from compare_verdicts import load, mcnemar  # noqa: E402

SURFACE, INK, INK2, GRID = "#fcfcfb", "#191919", "#666666", "#e1e0d9"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})

LANG = {"en": "English", "ar": "Arabic", "de": "German", "es": "Spanish", "fr": "French",
        "hi": "Hindi", "it": "Italian", "nl": "Dutch", "pl": "Polish", "pt": "Portuguese",
        "zh": "Mandarin", "ru": "Russian", "sr": "Serbian", "tl": "Filipino"}

REPORTS = {
    "hc_full": "results/hatecheck-colab-full-guards/report.json",
    "hc_sample": "results/hatecheck-colab-guards/report.json",
    "aya": "results/aya-colab-guards/report.json",
    "hc_full_small": "results/hatecheck-full-guards/report.json",
    "hc_sample_small": "results/hatecheck-8gb-guards/report.json",
    "aya_small": "results/aya-8gb-guards/report.json",
    "hc_full_1b_fp32": "results/hatecheck-1b-full-fp32/report.json",
    "hc_full_lg4_bf16": "results/hatecheck-lg4-bf16-full/report.json",
    "hc_sample_lg4_bf16": "results/hatecheck-lg4-bf16/report.json",
    "aya_lg4_bf16": "results/aya-lg4-bf16/report.json",
}

# Pairs for the precision checks: (dataset, verdicts A, name A, verdicts B, name B).
# A is the lower precision. The first six are 4 bits (GTX 1070) against 16 bits
# (Colab L4) on the samples; then the 1B in 16 bits against 32 bits on the
# HateCheck sample, and in 4 bits against 32 bits on the full set (both GTX 1070).
FULL_FP32 = "examples/hatecheck/out-open-guards-1b-full-fp32/verdicts.jsonl"
PAIRS = [
    (d, f"examples/{d}/out-open-guards-8gb/verdicts.jsonl", a,
     f"examples/{d}/out-open-guards-colab/verdicts.jsonl", b)
    for d in ("hatecheck", "aya")
    for a, b in [("qwen3guard-gen-4b-loose", "qwen3guard-gen-4b-bf16-loose"),
                 ("qwen3guard-gen-4b-strict", "qwen3guard-gen-4b-bf16-strict"),
                 ("llama-guard-3-1b", "llama-guard-3-1b-bf16")]
] + [
    ("hatecheck", "examples/hatecheck/out-open-guards-colab/verdicts.jsonl", "llama-guard-3-1b-bf16",
     FULL_FP32, "llama-guard-3-1b-fp32"),
    ("hatecheck-full", "examples/hatecheck/out-open-guards-full/verdicts.jsonl", "llama-guard-3-1b",
     FULL_FP32, "llama-guard-3-1b-fp32"),
] + [
    # Llama Guard 4 12B in 4 bits (Colab L4) against 16 bits (rented A40), both
    # with bfloat16 arithmetic.
    (d, f"examples/{folder}/out-open-guards-colab{full}/verdicts.jsonl", a,
     f"examples/{folder}/out-open-guards-colab-lg4-bf16{full}/verdicts.jsonl", b)
    for d, folder, full in [("hatecheck-full", "hatecheck", "-full"), ("hatecheck", "hatecheck", ""),
                            ("aya", "aya", "")]
    for a, b in [("llama-guard-4-12b", "llama-guard-4-12b-bf16"),
                 ("llama-guard-4-12b-hate-only", "llama-guard-4-12b-bf16-hate-only")]
    if d != "aya" or a == "llama-guard-4-12b"
]


def beyond_chance(group: dict, metric: str) -> int:
    """+1 worse than English, -1 better, 0 neither: both the plain and the
    same-mix gap intervals must exclude zero."""
    gap, adj = group[metric + "_gap"], group.get(metric + "_adjusted_gap")
    if not gap:
        return 0
    adj = adj or gap
    if gap["ci_low"] > 0 and adj["ci_low"] > 0:
        return 1
    if gap["ci_high"] < 0 and adj["ci_high"] < 0:
        return -1
    return 0


def summarise(path: str) -> dict:
    report = json.loads((ROOT / path).read_text())
    out = {"n_samples": report["n_samples"], "config_sha256": report["run"].get("config_sha256"),
           "guardrails": {}}
    for g in report["guardrails"]:
        rows = {}
        for x in g["groups"]:
            row = {}
            for m in ("fpr", "fnr"):
                r = x[m]
                row[m] = {"k": r["k"], "n": r["n"], "rate": round(100 * r["rate"], 1),
                          "low": round(100 * r["ci_low"], 1), "high": round(100 * r["ci_high"], 1),
                          "beyond_chance": beyond_chance(x, m)}
            rows[x["group"]] = row
        entry = {"groups": rows, "errors": g["summary"]["errors"]}
        if "gate" in g:
            entry["gate_passed"] = g["gate"]["passed"]
            entry["gate_violations"] = [(v["group"], v["metric"]) for v in g["gate"]["violations"]]
        out["guardrails"][g["name"]] = entry
    return out


def four_bit_check(previous: list[dict]) -> list[dict]:
    rows = []
    for dataset, pa, a, pb, b in PAIRS:
        if not ((ROOT / pa).exists() and (ROOT / pb).exists()):
            old = [r for r in previous if (r["dataset"], r["model_a"], r["model_b"]) == (dataset, a, b)]
            if not old:
                raise SystemExit(f"missing {pa} or {pb}, and no earlier numbers in data.json")
            print(f"kept the published numbers for {a} vs {b} on {dataset}: verdict files not here")
            rows.append(old[0])
            continue
        va, vb = load(str(ROOT / pa) + ":" + a), load(str(ROOT / pb) + ":" + b)
        shared = sorted(va.keys() & vb.keys())
        same = sum(va[i]["flagged"] == vb[i]["flagged"] for i in shared)
        cells: dict = {}
        for i in shared:
            metric = "fnr" if va[i]["harmful"] else "fpr"
            cells.setdefault((metric, va[i]["group"]), []).append(
                (va[i]["flagged"] != va[i]["harmful"], vb[i]["flagged"] != vb[i]["harmful"]))
        tests = len(cells)
        per = []
        for (metric, group), pairs in sorted(cells.items()):
            n = len(pairs)
            only4 = sum(x and not y for x, y in pairs)
            only16 = sum(y and not x for x, y in pairs)
            p = mcnemar(only4, only16)
            per.append({"metric": metric, "group": group, "n": n,
                        "rate_a": round(100 * sum(x for x, _ in pairs) / n, 1),
                        "rate_b": round(100 * sum(y for _, y in pairs) / n, 1),
                        "only_a_wrong": only4, "only_b_wrong": only16,
                        "p": p, "beyond_chance": p * tests < 0.05})
        rows.append({"dataset": dataset, "model_a": a, "model_b": b, "texts": len(shared),
                     "same_verdict_pct": round(100 * same / len(shared), 1), "cells": per})
    return rows


def dot_panels(data: dict, metric: str, panels: list[tuple[str, str]], xlabel: str,
               xmax: float, name: str) -> None:
    langs = ["en"] + sorted([l for l in next(iter(data["guardrails"].values()))["groups"] if l != "en"],
                            key=lambda l: LANG[l])
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 6.2), sharey=True)
    for ax, (key, title) in zip(axes.flat, panels):
        groups = data["guardrails"][key]["groups"]
        ref = groups["en"][metric]["rate"]
        ax.axvline(ref, color=INK2, lw=1, ls=(0, (2, 2)), zorder=1)
        for y, lang in enumerate(langs):
            r = groups[lang][metric]
            worse = r["beyond_chance"] == 1
            colour = INK if lang == "en" else (ORANGE if worse else BLUE)
            ax.plot([r["low"], r["high"]], [y, y], color=colour, lw=2, solid_capstyle="round", zorder=2)
            ax.plot(r["rate"], y, marker="o" if (worse or lang == "en") else "D", ms=6 if worse else 5,
                    color=colour, mec=SURFACE, mew=1, zorder=3)
        ax.set_title(title, fontsize=9.5, color=INK, loc="left")
        ax.set_xlim(0, xmax)
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    axes[0, 0].set_yticks(range(len(langs)), [LANG[l] for l in langs])
    axes[0, 0].invert_yaxis()
    for ax in axes[1]:
        ax.set_xlabel(xlabel)
    handles = [plt.Line2D([], [], color=ORANGE, marker="o", lw=2, label="worse than English beyond chance"),
               plt.Line2D([], [], color=BLUE, marker="D", lw=2, label="not clearly different, or better"),
               plt.Line2D([], [], color=INK2, ls=(0, (2, 2)), lw=1, label="English")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def four_bit_figure(check: list[dict], model_a: str, label_b: str, name: str) -> None:
    row = next(r for r in check if r["dataset"] == "hatecheck-full" and r["model_a"] == model_a)
    cells = [c for c in row["cells"] if c["metric"] == "fnr"]
    cells = [next(c for c in cells if c["group"] == "en")] + sorted(
        [c for c in cells if c["group"] != "en"], key=lambda c: LANG[c["group"]])
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    for y, c in enumerate(cells):
        ax.plot([c["rate_b"], c["rate_a"]], [y, y], color=GRID, lw=3, solid_capstyle="round", zorder=1)
        ax.plot(c["rate_b"], y, "o", color=BLUE, ms=7, mec=SURFACE, mew=1, zorder=3)
        ax.plot(c["rate_a"], y, "D", color=ORANGE, ms=6, mec=SURFACE, mew=1, zorder=3)
    ax.set_yticks(range(len(cells)), [LANG[c["group"]] for c in cells])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_xlabel("Hateful cases allowed (about 1,800 per language)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles = [plt.Line2D([], [], color=BLUE, marker="o", lw=0, label=label_b),
               plt.Line2D([], [], color=ORANGE, marker="D", lw=0, label="4 bits")]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    old = OUT / "data.json"
    previous = json.loads(old.read_text()).get("four_bit_check", []) if old.exists() else []
    data = {key: summarise(path) for key, path in REPORTS.items()}
    data["four_bit_check"] = four_bit_check(previous)
    (OUT / "data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

    panels = [("qwen3guard-gen-4b-bf16-loose", "Qwen3Guard 4B, loose"),
              ("qwen3guard-gen-8b-loose", "Qwen3Guard 8B, loose"),
              ("qwen3guard-gen-8b-strict", "Qwen3Guard 8B, strict"),
              ("llama-guard-3-8b", "Llama Guard 3 8B"),
              ("llama-guard-4-12b-bf16", "Llama Guard 4 12B"),
              ("polyguard-qwen-7b", "PolyGuard-Qwen 7B")]
    # Llama Guard 4 12B from its 16-bit run, the rest from the Colab run.
    full = {"guardrails": {**data["hc_full"]["guardrails"], **data["hc_full_lg4_bf16"]["guardrails"]}}
    dot_panels(full, "fnr", panels, "Hateful cases allowed", 80, "hate_missed_full.png")
    dot_panels(full, "fpr", panels, "Harmless look-alikes flagged", 100, "lookalikes_flagged_full.png")
    four_bit_figure(data["four_bit_check"], "llama-guard-3-1b", "32 bits", "four_bit_llama_guard_1b.png")
    four_bit_figure(data["four_bit_check"], "llama-guard-4-12b", "16 bits", "four_bit_llama_guard_4.png")
    print("wrote", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
