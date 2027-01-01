"""TMO module onboarding pipeline.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .constants import TOOL_VERSION

from .annotate import annotate_module
from .classify import classify_inventory
from .fix import apply_fixes, clone_nodes
from .grid import derive_frame
from .inventory import collect_inventory, module_slug
from .qc import QCContext, run_checks
from .report import findings_to_dicts, render_batch_summary, render_module_report, write_text
from .stubs import audit_endpoints
from .trackgraph import check_reachability
from .vmf_ast import parse_vmf_file, write_vmf_file


def _endpoint_dict(ep) -> dict:
    return {
        "label": ep.label,
        "entity_id": ep.entity_id,
        "pos": [round(ep.midpoint[0], 3), round(ep.midpoint[1], 3), round(ep.midpoint[2], 3)],
        "origin": [round(ep.origin[0], 3), round(ep.origin[1], 3), round(ep.origin[2], 3)],
        "yaw": ep.yaw,
        "heading": ep.heading,
        "z": round(ep.midpoint[2], 3),
        "side": ep.side,
        "cell": list(ep.cell) if ep.cell else None,
        "outward": list(ep.outward) if ep.outward else None,
        "hidden": ep.hidden,
        "visgroups": ep.visgroups,
        "source": ep.source,
        "along_edge_offset": ep.along_edge_offset,
        "plane_offset": ep.plane_offset,
        "centered": ep.centered,
        "internal_gap": ep.internal_gap,
        "double_track": ep.double_track,
        "dt_model": ep.dt_model,
        "issues": ep.issues,
    }


def _frame_dict(frame) -> dict:
    return {
        "shell_bbox": list(frame.shell_bbox) if frame.shell_bbox else None,
        "frame_bbox": list(frame.frame_bbox) if frame.frame_bbox else None,
        "snapped_min": list(frame.snapped_min) if frame.snapped_min else None,
        "snapped_max": list(frame.snapped_max) if frame.snapped_max else None,
        "shell_size": list(frame.shell_size) if frame.shell_size else None,
        "frame_size": list(frame.frame_size) if frame.frame_size else None,
        "shell_multiple_error": list(frame.shell_multiple_error) if frame.shell_multiple_error else None,
        "nx": frame.nx,
        "ny": frame.ny,
        "cells": [{"ix": c.ix, "iy": c.iy} for c in frame.cells],
        "notes": list(frame.notes),
    }


def analyze_nodes(nodes, module_name: str, after_fix: bool = False) -> dict:
    inv = collect_inventory(nodes)
    classification = classify_inventory(inv)
    frame = derive_frame(classification, sealed_shell=False)
    endpoints = audit_endpoints(classification, frame)
    reachability = check_reachability(inv, endpoints)
    ctx = QCContext(
        module_name=module_name,
        inventory=inv,
        classification=classification,
        frame=frame,
        endpoints=endpoints,
        after_fix=after_fix,
        reachability=reachability,
    )
    findings = run_checks(ctx)
    needs_review = any(f.severity in ("error", "review") for f in findings)
    return {
        "inventory": inv,
        "classification": classification,
        "frame": frame,
        "endpoints": endpoints,
        "findings": findings,
        "needs_review": needs_review,
        "reachability": reachability,
    }


def _source_fingerprint(source_path: Path) -> dict:
    data = source_path.read_bytes()
    mtime = datetime.fromtimestamp(source_path.stat().st_mtime, timezone.utc).isoformat()
    return {
        "source": str(source_path),
        "source_mtime": mtime,
        "source_sha256": hashlib.sha256(data).hexdigest(),
    }


def _tool_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parents[1],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def _refuse_overwrite(source_path: Path, onboarded_path: Path) -> None:
    if source_path.resolve() == onboarded_path.resolve():
        raise ValueError(f"refusing to overwrite input VMF: {source_path}")


def onboard_vmf(
    source: str | Path,
    out_dir: str | Path,
    apply_fix: bool = False,
    write_report: bool = True,
    gap_filler_model: str = "",
    relative_dir: str | Path | None = None,
) -> dict:
    source_path = Path(source)
    out_path = Path(out_dir)
    if relative_dir:
        out_path = out_path / relative_dir
    out_path.mkdir(parents=True, exist_ok=True)
    module_name = source_path.stem
    nodes = parse_vmf_file(source_path)
    original = analyze_nodes(nodes, module_name, after_fix=False)

    fixes: list[str] = []
    working = nodes
    if apply_fix:
        working = clone_nodes(nodes)
        working_analysis = analyze_nodes(working, module_name, after_fix=False)
        fixes = apply_fixes(
            working,
            working_analysis["inventory"],
            working_analysis["classification"],
            working_analysis["frame"],
            working_analysis["endpoints"],
            module_name,
            gap_filler_model=gap_filler_model,
        )
        # Re-collect after mutation so annotation sees the repaired tree.
        repaired = analyze_nodes(working, module_name, after_fix=True)
        annotate_module(working, repaired["classification"], repaired["endpoints"])
        final = analyze_nodes(working, module_name, after_fix=True)
    else:
        working = clone_nodes(nodes)
        annotate_module(working, original["classification"], original["endpoints"])
        final = analyze_nodes(working, module_name, after_fix=False)

    onboarded_name = f"{module_name}_onboarded.vmf"
    manifest_name = f"{module_name}.manifest.json"
    report_name = f"{module_name}.report.md"
    onboarded_path = out_path / onboarded_name
    _refuse_overwrite(source_path, onboarded_path)
    write_vmf_file(onboarded_path, working)

    # Re-parse the written file so QC reflects what downstream tools will read.
    written = parse_vmf_file(onboarded_path)
    written_analysis = analyze_nodes(written, module_name, after_fix=apply_fix)

    result = {
        "schema": "tmo-onboard-manifest/1",
        "project": "TMO",
        "author": "Metaladon",
        "module": module_name,
        "slug": module_slug(module_name),
        **_source_fingerprint(source_path),
        "onboarded_vmf": str(onboarded_path),
        "onboarded_at": datetime.now(timezone.utc).isoformat(),
        "tool_version": TOOL_VERSION,
        "tool_commit": _tool_commit(),
        "fixes_applied": apply_fix,
        "canonical_origin": "frame_min_xy_0_floor_z_0",
        "cell_size": 4080,
        "frame": _frame_dict(written_analysis["frame"]),
        "original_frame": _frame_dict(original["frame"]),
        "endpoints": [_endpoint_dict(ep) for ep in written_analysis["endpoints"]],
        "original_endpoints": [_endpoint_dict(ep) for ep in original["endpoints"]],
        "offsets": {
            "shell_multiple_error": _frame_dict(original["frame"]).get("shell_multiple_error"),
            "endpoints": [
                {
                    "label": ep.label,
                    "along_edge_offset": ep.along_edge_offset,
                    "plane_offset": ep.plane_offset,
                    "internal_gap": ep.internal_gap,
                }
                for ep in original["endpoints"]
            ],
        },
        "fixes": fixes,
        "qc": findings_to_dicts(written_analysis["findings"]),
        "original_qc": findings_to_dicts(original["findings"]),
        "needs_review": written_analysis["needs_review"],
        "reachability": {
            "status": written_analysis["reachability"].status,
            "pairs": [
                {
                    "start": pair.start,
                    "end": pair.end,
                    "status": pair.status,
                    "reason": pair.reason,
                }
                for pair in written_analysis["reachability"].pairs
            ],
        },
    }

    manifest_path = out_path / manifest_name
    manifest_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    result["manifest"] = str(manifest_path)

    if write_report:
        report_path = out_path / report_name
        write_text(report_path, render_module_report(result))
        result["report"] = str(report_path)
    return result


def _vmf_files(source_path: Path) -> list[Path]:
    if source_path.is_dir():
        files = []
        for path in source_path.rglob("*.vmf"):
            if not path.is_file():
                continue
            if "onboarded" in path.relative_to(source_path).parts:
                continue
            if path.name.endswith("_onboarded.vmf"):
                continue
            files.append(path)
        return sorted(files)
    return [source_path]


def onboard_path(
    source: str | Path,
    out_dir: str | Path,
    apply_fix: bool = False,
    write_report: bool = True,
    gap_filler_model: str = "",
) -> list[dict]:
    source_path = Path(source)
    files = _vmf_files(source_path)
    root = source_path if source_path.is_dir() else source_path.parent
    results = []
    for path in files:
        relative = path.parent.relative_to(root) if source_path.is_dir() else None
        results.append(
            onboard_vmf(
                path,
                out_dir,
                apply_fix=apply_fix,
                write_report=write_report,
                gap_filler_model=gap_filler_model,
                relative_dir=relative,
            )
        )
    if write_report and results:
        summary = render_batch_summary(results)
        write_text(Path(out_dir) / "batch_summary.md", summary)
    return results
