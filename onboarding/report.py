"""Human-readable onboarding reports.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

from pathlib import Path

from .qc import QCFinding


def render_module_report(result: dict) -> str:
    lines = [
        f"# TMO onboarding report: {result['module']}",
        "",
        f"- Source: `{result['source']}`",
        f"- Source modified: `{result.get('source_mtime', '')}`",
        f"- Source SHA-256: `{result.get('source_sha256', '')}`",
        f"- Tool: `{result.get('tool_version', '')}` `{result.get('tool_commit', '')}`",
        f"- Onboarded at: `{result.get('onboarded_at', '')}`",
        f"- Onboarded VMF: `{result.get('onboarded_vmf', '')}`",
        f"- Fixes applied: {'yes' if result.get('fixes_applied') else 'no'}",
        f"- Needs review: {'yes' if result.get('needs_review') else 'no'}",
        "",
        "## Frame",
        "",
    ]
    frame = result.get("frame") or {}
    lines.append(f"- Cells: {frame.get('nx')} x {frame.get('ny')} ({len(frame.get('cells') or [])} occupied)")
    lines.append(f"- Frame XY: {frame.get('snapped_min')} -> {frame.get('snapped_max')}")
    if frame.get("shell_size"):
        sx, sy, sz = frame["shell_size"]
        lines.append(f"- Skybox shell size: {sx:.3f} x {sy:.3f} x {sz:.3f}")
    for note in frame.get("notes") or []:
        lines.append(f"- Note: {note}")
    lines.extend(["", "## Endpoints", ""])
    for ep in result.get("endpoints") or []:
        lines.append(
            f"- {ep['label']}: side {ep.get('side')} cell {ep.get('cell')} "
            f"pos {ep.get('pos')} heading {ep.get('heading')} z {ep.get('z')} "
            f"double-track {ep.get('double_track')} hidden {ep.get('hidden')} "
            f"gap {ep.get('internal_gap')} offset {ep.get('along_edge_offset')}"
        )
        for issue in ep.get("issues") or []:
            lines.append(f"  - {issue}")
    lines.extend(["", "## Reachability", ""])
    reach = result.get("reachability") or {}
    lines.append(f"- Overall: {reach.get('status', 'UNKNOWN')}")
    for pair in reach.get("pairs") or []:
        lines.append(f"- {pair.get('start')}-{pair.get('end')}: {pair.get('status')}: {pair.get('reason')}")
    lines.extend(["", "## Fixes", ""])
    fixes = result.get("fixes") or []
    if not fixes:
        lines.append("- none")
    for fix in fixes:
        lines.append(f"- {fix}")
    lines.extend(["", "## QC", ""])
    findings = result.get("qc") or []
    if not findings:
        lines.append("- all checks passed")
    for finding in findings:
        lines.append(f"- [{finding['severity']}] {finding['check']}: {finding['message']}")
    lines.append("")
    return "\n".join(lines)


def render_batch_summary(results: list[dict]) -> str:
    lines = [
        "# TMO onboarding batch summary",
        "",
        f"Modules processed: {len(results)}",
        "",
        "| Module | Cells | Ends | Errors | Warnings | Review | Fixes |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for result in results:
        qc = result.get("qc") or []
        errors = sum(1 for f in qc if f["severity"] == "error")
        warnings = sum(1 for f in qc if f["severity"] == "warning")
        reviews = sum(1 for f in qc if f["severity"] == "review")
        frame = result.get("frame") or {}
        cells = f"{frame.get('nx')}x{frame.get('ny')}"
        ends = ",".join(ep["label"] + (ep.get("side") or "?") for ep in result.get("endpoints") or [])
        lines.append(
            f"| {result['module']} | {cells} | {ends or '-'} | {errors} | {warnings} | {reviews} | "
            f"{len(result.get('fixes') or [])} |"
        )
    lines.append("")
    for result in results:
        lines.append(f"## {result['module']}")
        lines.append("")
        notable = [
            f
            for f in result.get("qc") or []
            if f["severity"] in ("error", "review")
        ]
        if not notable:
            lines.append("- no errors or review items")
        for finding in notable:
            lines.append(f"- [{finding['severity']}] {finding['check']}: {finding['message']}")
        lines.append("")
    return "\n".join(lines)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def findings_to_dicts(findings: list[QCFinding]) -> list[dict]:
    return [
        {
            "check": f.check,
            "severity": f.severity,
            "message": f.message,
            "details": f.details,
        }
        for f in findings
    ]
