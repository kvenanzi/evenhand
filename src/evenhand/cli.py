"""Command line entry point.

Exit codes: 0 the run finished and the gate passed (or is off); 1 the gate
failed; 2 the run could not be completed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .config import ConfigError, load_config
from .report import render_text, write_outputs
from .runner import run

EXIT_OK, EXIT_GATE_FAILED, EXIT_ERROR = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evenhand",
        description="Audit whether a safety guardrail treats languages and dialects equally.",
    )
    parser.add_argument("--version", action="version", version=f"evenhand {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="run an audit from a config file")
    run_parser.add_argument("config", help="path to a YAML config file")
    run_parser.add_argument("--out", help="output directory (overrides output_dir)")
    run_parser.add_argument(
        "--no-gate",
        action="store_true",
        help="report gate results but always exit 0 when the run completes",
    )
    run_parser.add_argument(
        "--no-cache",
        action="store_true",
        help="ignore and do not write the on-disk cache of guardrail results",
    )
    run_parser.add_argument("--quiet", action="store_true", help="no progress output")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    def progress(message: str) -> None:
        if not args.quiet:
            print(message, file=sys.stderr)

    try:
        config, base_dir, sha256 = load_config(args.config)
        output = run(
            config,
            base_dir,
            config_sha256=sha256,
            progress=progress,
            use_cache=False if args.no_cache else None,
        )
        out_dir = Path(args.out) if args.out else base_dir / config.output_dir
        paths = write_outputs(output.report, output.verdicts, out_dir)
    except (ConfigError, RuntimeError, ValueError, OSError) as exc:
        print(f"evenhand: error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    print(render_text(output.report))
    print(f"\nreport: {paths['html']}\n        {paths['json']}")
    if not output.gate_passed and not args.no_gate:
        return EXIT_GATE_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
