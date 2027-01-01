"""Command-line interface for TMO module onboarding.

TMO Project. Author: Metaladon.

    python -m onboarding [input.vmf|dir] [--vmf-root DIR] [--out DIR] [--fix] [--report]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import onboard_path
from .report import render_batch_summary
from .settings import (
    MISSING_ROOT_MESSAGE,
    resolve_gap_filler_model,
    resolve_onboarded_dir,
    resolve_vmf_root,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m onboarding",
        description="Onboard TMO Hammer VMF modules into annotated, trusted copies.",
    )
    parser.add_argument("input", nargs="?", help="A module VMF file or a directory of VMF files")
    parser.add_argument("--vmf-root", help="Folder of original module VMFs. Overrides TMO_VMF_ROOT")
    parser.add_argument("--out", help="Output folder. Overrides TMO_ONBOARDED_DIR")
    parser.add_argument("--gap-filler-model", help="Model path used to fill exact 8-unit stub gaps")
    parser.add_argument("--fix", action="store_true", help="Apply safe repairs to the onboarded copy")
    parser.add_argument("--report", action="store_true", help="Write per-module Markdown reports and a batch summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    vmf_root = resolve_vmf_root(args.vmf_root)
    if args.input:
        source = Path(args.input)
    elif vmf_root is not None:
        source = vmf_root
    else:
        print(MISSING_ROOT_MESSAGE, file=sys.stderr)
        return 2
    if not source.exists():
        print(f"input not found: {source}", file=sys.stderr)
        return 2

    out_dir = resolve_onboarded_dir(vmf_root or (source if source.is_dir() else source.parent), args.out)
    if out_dir is None:
        print(MISSING_ROOT_MESSAGE, file=sys.stderr)
        return 2
    if source.is_dir() and out_dir.resolve() == source.resolve():
        print("refusing to write onboarded files into the original module folder", file=sys.stderr)
        return 2
    if source.is_file() and out_dir.resolve() == source.parent.resolve():
        print("refusing to write onboarded files into the original module folder", file=sys.stderr)
        return 2

    results = onboard_path(
        source,
        out_dir,
        apply_fix=args.fix,
        write_report=args.report,
        gap_filler_model=resolve_gap_filler_model(args.gap_filler_model),
    )
    print(render_batch_summary(results))
    print(f"Wrote {len(results)} module(s) to {out_dir}")
    return 0
