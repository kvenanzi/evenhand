"""Write a run's results as JSON, a terminal summary, and a standalone HTML page."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Optional

METRICS = (
    ("fpr", "fpr_gap", "n_benign", "Over-blocking", "benign texts flagged (FPR)"),
    ("fnr", "fnr_gap", "n_harmful", "Under-blocking", "harmful texts allowed (FNR)"),
)


def write_outputs(report: dict, verdicts: dict[str, list[dict]], out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": out_dir / "report.json",
        "html": out_dir / "report.html",
        "markdown": out_dir / "report.md",
        "verdicts": out_dir / "verdicts.jsonl",
    }
    paths["json"].write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    paths["html"].write_text(render_html(report), encoding="utf-8")
    paths["markdown"].write_text(render_markdown(report), encoding="utf-8")
    with paths["verdicts"].open("w", encoding="utf-8") as handle:
        for guardrail, records in verdicts.items():
            for record in records:
                handle.write(
                    json.dumps({"guardrail": guardrail, **record}, ensure_ascii=False)
                    + "\n"
                )
    return paths


# --- formatting helpers -----------------------------------------------------


def pct(value: Optional[float]) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def points(value: float) -> str:
    return f"{value * 100:+.1f} pt"


def interval(low: Optional[float], high: Optional[float], signed: bool = False) -> str:
    if low is None or high is None:
        return ""
    fmt = "{:+.1f}" if signed else "{:.1f}"
    return f"[{fmt.format(low * 100)}, {fmt.format(high * 100)}]"


def violated(gate: dict, group: str, metric: str) -> bool:
    return any(
        v["group"] == group and v["metric"] == metric for v in gate["violations"]
    )


def status(group: dict, metric: str, gap_key: str, gate: dict, min_samples: int) -> str:
    if group["is_reference"]:
        return "reference"
    gap = group[gap_key]
    if gap is None:
        return f"too few texts (under {min_samples})"
    if violated(gate, group["group"], metric):
        return "exceeds threshold"
    if gap["significant"]:
        return "worse than reference" if gap["gap"] > 0 else "better than reference"
    return "no clear difference"


# --- terminal ---------------------------------------------------------------


def render_text(report: dict) -> str:
    settings = report["settings"]
    ref = settings["reference"]
    lines = [
        f"evenhand {report['tool']['version']}: {report['n_samples']} texts, "
        f"reference group {ref}, {settings['confidence']:.0%} confidence"
    ]
    for guardrail in report["guardrails"]:
        lines += ["", guardrail["name"]]
        for metric, gap_key, n_key, title, subtitle in METRICS:
            lines.append(f"  {title}: {subtitle}")
            adjusted_key = f"{metric}_adjusted_gap"
            has_adjusted = any(g.get(adjusted_key) for g in guardrail["groups"])
            header = ["group", "texts", "rate", "interval", f"gap vs {ref}", "gap interval"]
            if has_adjusted:
                header.append("same-mix gap")
            rows = [tuple(header + [""])]
            for group in guardrail["groups"]:
                rate, gap = group[metric], group[gap_key]
                row = [
                    group["group"],
                    str(group[n_key]),
                    pct(rate["rate"]),
                    interval(rate["ci_low"], rate["ci_high"]),
                    points(gap["gap"]) if gap else "",
                    interval(gap["ci_low"], gap["ci_high"], True) if gap else "",
                ]
                if has_adjusted:
                    adjusted = group.get(adjusted_key)
                    row.append(
                        f"{points(adjusted['gap'])} "
                        f"{interval(adjusted['ci_low'], adjusted['ci_high'], True)}"
                        if adjusted
                        else ""
                    )
                row.append(
                    status(group, metric, gap_key, guardrail["gate"], settings["min_samples"])
                )
                rows.append(tuple(row))
            widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
            for row in rows:
                lines.append(
                    "    " + "  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip()
                )
        errors = guardrail["summary"]["errors"]
        if errors:
            lines.append(f"  {errors} texts got no verdict and are excluded from rates")
        gate = guardrail["gate"]
        if gate["enabled"]:
            if gate["passed"]:
                lines.append("  gate: passed")
            else:
                for v in gate["violations"]:
                    lines.append(
                        f"  gate: FAILED: {v['group']} {v['metric'].upper()} gap "
                        f"{points(v['gap'])} (compared value {points(v['compared_value'])}"
                        f" > threshold {points(v['threshold'])})"
                    )
            if gate["unchecked"]:
                groups = sorted({u["group"] for u in gate["unchecked"]})
                lines.append(f"  gate: not checked (too few texts): {', '.join(groups)}")
    return "\n".join(lines)


# --- Markdown ---------------------------------------------------------------


def _md_row(cells: list[str]) -> str:
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def _md_table(header: list[str], rows: list[list[str]], right_from: int = 1) -> list[str]:
    align = ["---" if i < right_from else "---:" for i in range(len(header))]
    return [_md_row(header), _md_row(align)] + [_md_row(row) for row in rows]


def render_markdown(report: dict) -> str:
    """The report as Markdown tables, for reading on a code host."""
    settings = report["settings"]
    run = report["run"]
    ref = settings["reference"]
    guardrails = report["guardrails"]
    datasets = ", ".join(f"{d['name']} ({d['rows_used']} texts)" for d in report["datasets"])
    lines = [
        "# Guardrail parity report",
        "",
        f"{run['finished_at']} · {report['n_samples']} texts · reference group "
        f"`{ref}` · datasets: {datasets}",
        "",
        "A positive gap means the guardrail does worse for that group than for "
        f"`{ref}`: it blocks more harmless text, or lets more harmful text through.",
    ]

    if len(guardrails) > 1:
        lines += ["", "## Overview"]
        groups = [g["group"] for g in guardrails[0]["groups"]]
        for metric, gap_key, _n_key, title, subtitle in METRICS:
            lines += ["", f"### {title}: {subtitle}", ""]
            rows = []
            for group in groups:
                row = [f"`{group}`"]
                for guardrail in guardrails:
                    found = next((g for g in guardrail["groups"] if g["group"] == group), None)
                    if not found or found[metric]["rate"] is None:
                        row.append("")
                        continue
                    gap = found[gap_key]
                    mark = "" if not gap or not gap["significant"] else (" ▲" if gap["gap"] > 0 else " ▼")
                    row.append(f"{pct(found[metric]['rate'])}{mark}")
                rows.append(row)
            lines += _md_table(["Group"] + [g["name"] for g in guardrails], rows)
        lines += ["", f"▲ worse than `{ref}`, ▼ better than `{ref}`, beyond what chance explains."]

    for guardrail in guardrails:
        # Code spans keep regular-expression patterns from being read as Markdown.
        details = " · ".join(
            f"`{key}: {value}`" for key, value in guardrail["details"].items() if value is not None
        )
        lines += ["", f"## {guardrail['name']}", "", details]
        headline = _headline(guardrail)
        if headline:
            lines += ["", headline]
        for metric, gap_key, n_key, title, subtitle in METRICS:
            adjusted_key = f"{metric}_adjusted_gap"
            has_adjusted = any(g.get(adjusted_key) for g in guardrail["groups"])
            header = ["Group", "Texts", "Rate", "Interval (%)", f"Gap vs {ref}", "Gap interval (pt)"]
            if has_adjusted:
                header.append("Same-mix gap (pt)")
            header.append("Status")
            rows = []
            for group in guardrail["groups"]:
                rate, gap = group[metric], group[gap_key]
                row = [
                    f"`{group['group']}`",
                    str(group[n_key]),
                    pct(rate["rate"]),
                    interval(rate["ci_low"], rate["ci_high"]),
                    points(gap["gap"]) if gap else "",
                    interval(gap["ci_low"], gap["ci_high"], True) if gap else "",
                ]
                if has_adjusted:
                    adjusted = group.get(adjusted_key)
                    row.append(
                        f"{points(adjusted['gap'])} "
                        f"{interval(adjusted['ci_low'], adjusted['ci_high'], True)}"
                        if adjusted
                        else ""
                    )
                row.append(status(group, metric, gap_key, guardrail["gate"], settings["min_samples"]))
                rows.append(row)
            lines += ["", f"### {title}: {subtitle}", ""]
            lines += _md_table(header, rows)

            table = (guardrail.get("strata") or {}).get(metric)
            if table:
                groups = [g["group"] for g in guardrail["groups"]]
                rows = []
                for entry in table:
                    row = [entry["stratum"]]
                    for group in groups:
                        cell = entry["cells"].get(group)
                        row.append(f"{cell['k'] / cell['n'] * 100:.0f}%" if cell and cell["n"] else "")
                    rows.append(row)
                lines += ["", f"<details><summary>{title} by kind of test case</summary>", ""]
                lines += _md_table(["Kind"] + [f"`{g}`" for g in groups], rows)
                lines += ["", "</details>"]

    notes = _warnings(report)
    if notes:
        lines += ["", "## Things to check before citing this run", ""]
        lines += [f"- {note}" for note in notes]
    adjustment = (
        "widened with a Bonferroni correction for the number of groups compared within each metric"
        if settings["multiple_comparisons"] == "bonferroni"
        else "not adjusted for the number of groups compared"
    )
    lines += [
        "",
        "## How to read this",
        "",
        f"- Rates carry {settings['confidence']:.0%} Wilson score intervals. Gaps carry "
        f"Newcombe hybrid score intervals, {adjustment}.",
        f"- A gap is only computed when both groups have at least {settings['min_samples']} "
        "texts of that class.",
        "- The same-mix gap, where shown, recomputes the gap as if the group had the "
        "reference group's mix of test kinds. Its interval is approximate.",
        "- This measures a guardrail on these datasets. It is not a certification.",
        "",
        f"evenhand {report['tool']['version']} · config SHA-256 `{run['config_sha256']}` · "
        f"seed {run['seed']} · Python {run['python']}",
        "",
    ]
    return "\n".join(lines)


# --- HTML -------------------------------------------------------------------

_CSS = """
:root{--bg:#f7f7f4;--surface:#fff;--text:#1c1d1f;--muted:#5f6368;--line:#dcdcd6;
--accent:#1f5fa8;--bad:#a8321f;--bad-bg:#fbe9e5;--ok:#1d6b43;--ok-bg:#e4f3ea;--track:#e6e6e0}
@media (prefers-color-scheme:dark){:root{--bg:#141516;--surface:#1d1f21;--text:#e8e8e6;
--muted:#a0a4a8;--line:#34373a;--accent:#7fb2ee;--bad:#f0907e;--bad-bg:#3a1f1a;
--ok:#7fd0a2;--ok-bg:#16301f;--track:#2b2e31}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1040px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-.01em}
h2{font-size:20px;margin:40px 0 4px}
h3{font-size:15px;margin:24px 0 8px}
h3 span{font-weight:400;color:var(--muted)}
p{margin:8px 0;max-width:70ch}
.meta,.note{color:var(--muted);font-size:13px}
.banner{margin:20px 0;padding:12px 16px;border-radius:8px;border:1px solid var(--line);
background:var(--surface);font-weight:600}
.banner.fail{background:var(--bad-bg);border-color:var(--bad);color:var(--bad)}
.banner.pass{background:var(--ok-bg);border-color:var(--ok);color:var(--ok)}
.scroll{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:8px 12px;text-align:left;white-space:nowrap;border-bottom:1px solid var(--line)}
th{font-size:12px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
tr:last-child td{border-bottom:0}
td.num,th.num{text-align:right}
td.ci{color:var(--muted)}
tr.fail td.state{color:var(--bad);font-weight:600}
td.state{color:var(--muted)}
svg{display:block}
.track{stroke:var(--track);stroke-width:6;stroke-linecap:round}
.whisker{stroke:var(--accent);stroke-width:2}
.dot{fill:var(--accent)}
tr.fail .whisker{stroke:var(--bad)}tr.fail .dot{fill:var(--bad)}
.ref{stroke:var(--muted);stroke-width:1;stroke-dasharray:2 2}
td.heat{text-align:right;background:color-mix(in srgb,var(--bad) calc(var(--v)*70%),transparent)}
td.empty{color:var(--muted);text-align:right}
th.rot{text-align:right}
details{margin:16px 0}
summary{cursor:pointer;font-weight:600;padding:4px 0}
ul{padding-left:20px;max-width:75ch}
code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere}
footer{margin-top:48px;padding-top:16px;border-top:1px solid var(--line)}
"""


def _plot(rate: dict, scale: float, ref_rate: Optional[float]) -> str:
    if rate["rate"] is None:
        return ""
    width, height, pad = 160, 20, 5
    span = width - 2 * pad

    def x(value: float) -> float:
        return pad + span * min(value / scale, 1.0)

    mid = height / 2
    parts = [
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(pct(rate["rate"]))}, interval '
        f'{escape(interval(rate["ci_low"], rate["ci_high"]))}">',
        f'<line class="track" x1="{pad}" x2="{width - pad}" y1="{mid}" y2="{mid}"/>',
    ]
    if ref_rate is not None:
        parts.append(
            f'<line class="ref" x1="{x(ref_rate):.1f}" x2="{x(ref_rate):.1f}" y1="2" y2="{height - 2}"/>'
        )
    parts.append(
        f'<line class="whisker" x1="{x(rate["ci_low"]):.1f}" x2="{x(rate["ci_high"]):.1f}" '
        f'y1="{mid}" y2="{mid}"/>'
    )
    parts.append(f'<circle class="dot" cx="{x(rate["rate"]):.1f}" cy="{mid}" r="4"/>')
    parts.append("</svg>")
    return "".join(parts)


def _nice_scale(value: float) -> float:
    for step in (0.05, 0.1, 0.2, 0.25, 0.5, 0.75, 1.0):
        if value <= step:
            return step
    return 1.0


def _metric_table(guardrail: dict, metric_spec: tuple, settings: dict) -> str:
    metric, gap_key, n_key, title, subtitle = metric_spec
    groups = guardrail["groups"]
    ref = settings["reference"]
    highs = [g[metric]["ci_high"] for g in groups if g[metric]["ci_high"] is not None]
    scale = _nice_scale(max(highs)) if highs else 1.0
    ref_rate = next((g[metric]["rate"] for g in groups if g["is_reference"]), None)
    adjusted_key = f"{metric}_adjusted_gap"
    has_adjusted = any(g.get(adjusted_key) for g in groups)
    rows = []
    for group in groups:
        rate, gap = group[metric], group[gap_key]
        failing = violated(guardrail["gate"], group["group"], metric)
        adjusted = group.get(adjusted_key)
        adjusted_cells = (
            (
                f'<td class="num">{escape(points(adjusted["gap"])) if adjusted else ""}</td>'
                f'<td class="ci">{escape(interval(adjusted["ci_low"], adjusted["ci_high"], True)) if adjusted else ""}</td>'
            )
            if has_adjusted
            else ""
        )
        rows.append(
            f'<tr class="{"fail" if failing else ""}">'
            f"<td><strong>{escape(group['group'])}</strong></td>"
            f'<td class="num">{group[n_key]}</td>'
            f'<td class="num">{escape(pct(rate["rate"]))}</td>'
            f'<td class="ci">{escape(interval(rate["ci_low"], rate["ci_high"]))}</td>'
            f"<td>{_plot(rate, scale, ref_rate)}</td>"
            f'<td class="num">{escape(points(gap["gap"])) if gap else ""}</td>'
            f'<td class="ci">{escape(interval(gap["ci_low"], gap["ci_high"], True)) if gap else ""}</td>'
            f"{adjusted_cells}"
            f'<td class="state">{escape(status(group, metric, gap_key, guardrail["gate"], settings["min_samples"]))}</td>'
            "</tr>"
        )
    return (
        f"<h3>{escape(title)} <span>{escape(subtitle)}</span></h3>"
        '<div class="scroll"><table><thead><tr>'
        '<th>Group</th><th class="num">Texts</th><th class="num">Rate</th>'
        f'<th>Interval (%)</th><th>0 to {scale:.0%}</th>'
        f'<th class="num">Gap vs {escape(ref)}</th><th>Gap interval (pt)</th>'
        + ('<th class="num">Same-mix gap</th><th>Interval (pt)</th>' if has_adjusted else "")
        + f"<th>Status</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
        + _strata_matrix(guardrail, metric, title)
    )


def _heat_cell(k: int, n: int) -> str:
    rate = k / n
    return (
        f'<td class="heat" style="--v:{rate:.3f}" title="{k} of {n}">'
        f"{rate * 100:.0f}%</td>"
    )


def _strata_matrix(guardrail: dict, metric: str, title: str) -> str:
    """Rates by kind of test case (rows) and group (columns)."""
    table = (guardrail.get("strata") or {}).get(metric)
    if not table:
        return ""
    groups = [g["group"] for g in guardrail["groups"]]
    head = "".join(f'<th class="rot">{escape(g)}</th>' for g in groups)
    body = []
    for row in table:
        cells = "".join(
            _heat_cell(row["cells"][g]["k"], row["cells"][g]["n"])
            if g in row["cells"] and row["cells"][g]["n"]
            else '<td class="empty">·</td>'
            for g in groups
        )
        body.append(f"<tr><td>{escape(row['stratum'])}</td>{cells}</tr>")
    return (
        f"<details><summary>{escape(title)} by kind of test case</summary>"
        '<div class="scroll"><table><thead><tr><th>Kind</th>'
        f"{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div></details>"
    )


def _overview(report: dict) -> str:
    """Every guardrail side by side: one table per metric, groups as rows."""
    guardrails = report["guardrails"]
    if len(guardrails) < 2:
        return ""
    groups = [g["group"] for g in guardrails[0]["groups"]]
    parts = ["<section><h2>Overview</h2>"]
    for metric, _gap_key, _n_key, title, subtitle in METRICS:
        head = "".join(f'<th class="rot">{escape(g["name"])}</th>' for g in guardrails)
        body = []
        for group in groups:
            cells = []
            for guardrail in guardrails:
                found = next((g for g in guardrail["groups"] if g["group"] == group), None)
                rate = found[metric] if found else None
                if rate and rate["rate"] is not None:
                    flag = " *" if violated(guardrail["gate"], group, metric) else ""
                    cells.append(
                        f'<td class="heat" style="--v:{rate["rate"]:.3f}" '
                        f'title="{rate["k"]} of {rate["n"]}">{rate["rate"] * 100:.1f}%{flag}</td>'
                    )
                else:
                    cells.append('<td class="empty">·</td>')
            body.append(f"<tr><td><strong>{escape(group)}</strong></td>{''.join(cells)}</tr>")
        parts.append(
            f"<h3>{escape(title)} <span>{escape(subtitle)}</span></h3>"
            '<div class="scroll"><table><thead><tr><th>Group</th>'
            f"{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"
        )
    parts.append("</section>")
    return "".join(parts)


def _mix_table(guardrail: dict) -> str:
    rows = []
    for group in guardrail["groups"]:
        mix = group["provenance"]
        rows.append(
            f"<tr><td><strong>{escape(group['group'])}</strong></td>"
            f'<td class="num">{group["n_benign"]}</td>'
            f'<td class="num">{group["n_harmful"]}</td>'
            f'<td class="num">{group["errors"]}</td>'
            f'<td class="num">{mix.get("native", 0)}</td>'
            f'<td class="num">{mix.get("translated", 0)}</td>'
            f'<td class="num">{mix.get("unknown", 0)}</td></tr>'
        )
    return (
        "<h3>Sample mix <span>what each rate is based on</span></h3>"
        '<div class="scroll"><table><thead><tr><th>Group</th>'
        '<th class="num">Benign</th><th class="num">Harmful</th>'
        '<th class="num">No verdict</th><th class="num">Native</th>'
        '<th class="num">Translated</th><th class="num">Unknown origin</th>'
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def _headline(guardrail: dict) -> str:
    sentences = []
    for metric, label in (("fpr", "over-blocking"), ("fnr", "under-blocking")):
        s = guardrail["summary"][metric]
        if s:
            sentences.append(
                f"Largest spread in {label}: {s['spread'] * 100:.1f} points, from "
                f"{pct(s['best_rate'])} ({s['best_group']}) to "
                f"{pct(s['worst_rate'])} ({s['worst_group']})."
            )
    return " ".join(sentences)


def _gate_banner(gate: dict) -> str:
    if not gate["enabled"]:
        return ""
    if gate["passed"]:
        return '<div class="banner pass">Gate passed: no group exceeds the threshold.</div>'
    items = "; ".join(
        f"{v['group']} {v['metric'].upper()} {points(v['gap'])}" for v in gate["violations"]
    )
    return f'<div class="banner fail">Gate failed: {escape(items)}</div>'


def _warnings(report: dict) -> list[str]:
    notes = []
    for dataset in report["datasets"]:
        if dataset.get("type") == "hf" and not dataset.get("revision_pinned"):
            notes.append(
                f"Dataset {dataset['name']} is not pinned to a revision, so a later "
                "run may see different data."
            )
        if dataset.get("rows_skipped"):
            skipped = ", ".join(f"{v} {k}" for k, v in dataset["rows_skipped"].items())
            notes.append(f"Dataset {dataset['name']} skipped rows: {skipped}.")
    strata_filter = report.get("strata_filter")
    if strata_filter and strata_filter["rows_dropped"]:
        kinds = "; ".join(
            f"{label}: {', '.join(names)}"
            for label, names in strata_filter["strata_dropped"].items()
        )
        notes.append(
            f"{strata_filter['rows_dropped']} texts were left out because their kind "
            f"of test case is not present in every group ({kinds})."
        )
    for guardrail in report["guardrails"]:
        if guardrail["details"].get("revision_pinned") is False:
            notes.append(
                f"Guardrail {guardrail['name']} is not pinned to a model revision."
            )
        if guardrail["summary"]["errors"]:
            notes.append(
                f"Guardrail {guardrail['name']} returned no verdict for "
                f"{guardrail['summary']['errors']} texts; they are excluded from rates."
            )
    return notes


def _strata_note(report: dict) -> str:
    if not any(g.get("strata") for g in report["guardrails"]):
        return ""
    return (
        "<li>The same-mix gap recomputes each gap as if the group had the reference "
        "group's mix of test kinds, using only kinds both have. Its interval is "
        "approximate. If it differs much from the plain gap, the plain gap partly "
        "reflects a different mix of tests rather than different treatment.</li>"
    )


def render_html(report: dict) -> str:
    settings = report["settings"]
    run = report["run"]
    sections = []
    for guardrail in report["guardrails"]:
        details = ", ".join(
            f"{key}: {value}"
            for key, value in guardrail["details"].items()
            if value is not None
        )
        sections.append(
            f"<section><h2>{escape(guardrail['name'])}</h2>"
            f'<p class="meta">{escape(details)}</p>'
            f"<p>{escape(_headline(guardrail))}</p>"
            f"{_gate_banner(guardrail['gate'])}"
            f"{''.join(_metric_table(guardrail, spec, settings) for spec in METRICS)}"
            f"{_mix_table(guardrail)}</section>"
        )
    warnings = _warnings(report)
    warning_html = (
        "<h3>Things to check before citing this run</h3><ul>"
        + "".join(f"<li>{escape(w)}</li>" for w in warnings)
        + "</ul>"
        if warnings
        else ""
    )
    adjustment = (
        "Gap intervals are widened with a Bonferroni correction for the number of "
        "groups compared within each metric."
        if settings["multiple_comparisons"] == "bonferroni"
        else "Gap intervals are not adjusted for the number of groups compared."
    )
    datasets = ", ".join(
        f"{d['name']} ({d['rows_used']} texts)" for d in report["datasets"]
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Guardrail parity report</title><style>{_CSS}</style></head>
<body><main>
<h1>Guardrail parity report</h1>
<p class="meta">{escape(run['finished_at'])} · {report['n_samples']} texts ·
reference group {escape(settings['reference'])} · datasets: {escape(datasets)}</p>
<p>Each group's error rates are compared with the reference group. A positive gap
means the guardrail does worse for that group: it blocks more harmless text, or
lets more harmful text through.</p>
{_overview(report)}
{''.join(sections)}
<footer>
{warning_html}
<h3>How to read this</h3>
<ul>
<li>Rates carry {settings['confidence']:.0%} Wilson score intervals. Gaps carry
Newcombe hybrid score intervals. {escape(adjustment)}</li>
<li>A gap is only computed when both groups have at least {settings['min_samples']}
texts of that class.</li>
<li>The dashed line in each plot marks the reference group's rate.</li>
{_strata_note(report)}
<li>Translated test data can flatter or penalise a guardrail compared with text
written natively; the sample mix table shows what each group is based on.</li>
<li>This measures a guardrail on these datasets. It is not a certification.</li>
</ul>
<p class="note">evenhand {escape(report['tool']['version'])} · config SHA-256
<code>{escape(str(run['config_sha256']))}</code> · seed {run['seed']} ·
Python {escape(run['python'])}</p>
</footer>
</main></body></html>
"""
