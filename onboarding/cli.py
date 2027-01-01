"""Command-line interface for TMO module onboarding.

TMO Project. Author: Metaladon.

    python -m onboarding <input.vmf|dir> --out <dir> [--fix] [--report]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import onboard_path
from .report import render_batch_summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m onboarding",
        description="Onboard TMO Hammer VMF modules into annotated, trusted copies.",
    )
    parser.add_argument("input", help="A module VMF file or a directory of VMF files")
    parser.add_argument("--out", required=True, help="Output directory for onboarded VMFs, manifests, and reports")
    parser.add_argument("--fix", action="store_true", help="Apply safe repairs to the onboarded copy")
    parser.add_argument("--report", action="store_true", help="Write per-module Markdown reports and a batch summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    source = Path(args.input)
    if not source.exists():
        print(f"input not found: {source}", file=sys.stderr)
        return 2
    results = onboard_path(source, args.out, apply_fix=args.fix, write_report=args.report)
    print(render_batch_summary(results))
    print(f"Wrote {len(results)} module(s) to {args.out}")
    return 0
