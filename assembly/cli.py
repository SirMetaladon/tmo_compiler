"""Command-line interface for the TMO assembler.

TMO Project. Author: Metaladon.

    python -m assembly route.json --out DIR
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import assemble_route
from .report import render_report
from .route import RouteError
from .settings import (
    MISSING_ROOT_MESSAGE,
    resolve_assembled_dir,
    resolve_gap_filler_model,
    resolve_onboarded_dir,
    resolve_vertical_clearance,
    resolve_vmf_root,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m assembly",
        description="Assemble onboarded TMO modules from a route file.",
    )
    parser.add_argument("route", help="Route JSON file")
    parser.add_argument("--vmf-root", help="Folder of original module VMFs. Overrides TMO_VMF_ROOT")
    parser.add_argument("--onboarded", help="Folder of onboarded VMFs and manifests. Overrides TMO_ONBOARDED_DIR")
    parser.add_argument("--out", help="Output folder for the assembled map. Overrides TMO_ASSEMBLED_DIR")
    parser.add_argument("--gap-filler-model", help="Model used to fill exact 8-unit stub gaps")
    parser.add_argument("--clearance", help="Vertical clearance in Hammer units when modules share a cell")
    parser.add_argument(
        "--bridge-double-track",
        action="store_true",
        help="Remove paired double-track split switches and bridge the joint. Default is off.",
    )
    parser.add_argument("--stem", help="Output file stem. Defaults to the route file stem")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    vmf_root = resolve_vmf_root(args.vmf_root)
    onboarded = resolve_onboarded_dir(vmf_root, args.onboarded)
    if onboarded is None:
        print(MISSING_ROOT_MESSAGE, file=sys.stderr)
        return 2
    out_dir = resolve_assembled_dir(vmf_root, onboarded, args.out)
    if out_dir is None:
        print("assembled output folder is not set. Pass --out or set TMO_ASSEMBLED_DIR.", file=sys.stderr)
        return 2
    if vmf_root is not None and out_dir.resolve() == vmf_root.resolve():
        print("refusing to write assembled files into the original module folder", file=sys.stderr)
        return 2
    if onboarded.resolve() == out_dir.resolve():
        print("refusing to write assembled files into the onboarded folder", file=sys.stderr)
        return 2

    try:
        result = assemble_route(
            args.route,
            onboarded_dir=onboarded,
            output_dir=out_dir,
            vertical_clearance=resolve_vertical_clearance(args.clearance),
            gap_filler_model=resolve_gap_filler_model(args.gap_filler_model),
            bridge_double_track=args.bridge_double_track,
            output_stem=args.stem,
        )
    except (RouteError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(render_report(result))
    print(f"Wrote {result['output_vmf']}")
    return 1 if result["errors"] else 0
