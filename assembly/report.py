"""Assembly report writer.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

from pathlib import Path


def render_report(result: dict) -> str:
    lines = [
        "# TMO assembly report",
        "",
        "Author: Metaladon",
        "",
        f"- Route: `{result.get('route')}`",
        f"- Output VMF: `{result.get('output_vmf')}`",
        f"- Modules: {len(result.get('modules') or [])}",
        f"- Vertical clearance: {result.get('vertical_clearance')}u",
        f"- Double-track bridge: {'on' if result.get('bridge_double_track') else 'off'}",
        "",
        "## Placement",
        "",
        "| # | Module | Entry | Rot | Translation (X, Y, Z) |",
        "|---|---|---|---:|---|",
    ]
    for module in result.get("modules") or []:
        t = module["translation"]
        lines.append(
            f"| {module['index'] + 1} | `{module['name']}` | {module['entry']} | "
            f"{module['rot_z_deg']} | ({t[0]:.3f}, {t[1]:.3f}, {t[2]:.3f}) |"
        )
    lines.extend(["", "## Joints", ""])
    lines.append("| Joint | From -> To | World pos | Error | Opposite | Double-track |")
    lines.append("|---|---|---|---:|---|---|")
    for joint in result.get("joints") or []:
        pos = joint["from_pos"]
        dt = "yes" if joint["from_double_track"] and joint["to_double_track"] else "no"
        lines.append(
            f"| {joint['index']} | `{joint['from_module']}` {joint['from_end']} -> "
            f"`{joint['to_module']}` {joint['to_end']} | "
            f"({pos[0]:.3f}, {pos[1]:.3f}, {pos[2]:.3f}) | {joint['distance']:.3f} | "
            f"{'yes' if joint['normals_opposite'] else 'no'} | {dt} |"
        )
    lines.extend(["", "## Joint mating", ""])
    mating = result.get("mating") or {}
    for line in mating.get("log") or []:
        lines.append(f"- {line}")
    for line in mating.get("double_track") or []:
        lines.append(f"- {line}")
    for line in mating.get("gap_fills") or []:
        lines.append(f"- {line}")
    if mating.get("seals"):
        lines.append(f"- Sealing brushes: {len(mating['seals'])}")
        for seal in mating["seals"]:
            lines.append(f"  - joint {seal['joint']}: {seal['kind']}")
    lines.extend(["", "## Environment entities", ""])
    lines.append(f"- Kept: {result.get('kept_env_entities')}")
    lines.append(f"- Stripped duplicates: {len(result.get('stripped_env_entities') or [])}")
    lines.extend(["", "## Source limits", ""])
    limits = (result.get("validation") or {}).get("limits") or {}
    if limits:
        cap = limits.get("limits") or {}
        lines.append("| Metric | Count | Limit |")
        lines.append("|---|---:|---:|")
        lines.append(f"| Brushes | {limits.get('brushes')} | {cap.get('brushes')} |")
        lines.append(f"| Sides | {limits.get('sides')} | {cap.get('sides')} |")
        lines.append(f"| Displacements | {limits.get('displacements')} | {cap.get('displacements')} |")
        lines.append(f"| Entities | {limits.get('entities')} | {cap.get('entities')} |")
        lines.append(f"| Fits +/-16384 | {'yes' if limits.get('fits_16384') else 'no'} | 16384 |")
        bounds = limits.get("bounds") or {}
        if bounds:
            mn, mx = bounds.get("min"), bounds.get("max")
            lines.append(
                f"- Bounds: X[{mn[0]:.1f},{mx[0]:.1f}] Y[{mn[1]:.1f},{mx[1]:.1f}] Z[{mn[2]:.1f},{mx[2]:.1f}]"
            )
    lines.extend(["", "## Leak-risk check", ""])
    leaks = (result.get("validation") or {}).get("leaks") or {}
    openings = leaks.get("openings") or []
    if not openings:
        lines.append("- No outer-hull openings found.")
    else:
        lines.append(f"- Openings: {len(openings)}")
        for opening in openings:
            lines.append(f"  - {opening}")
    lines.extend(["", "## Errors and warnings", ""])
    errors = result.get("errors") or []
    warnings = result.get("warnings") or []
    if not errors:
        lines.append("- Errors: none")
    else:
        for error in errors:
            lines.append(f"- ERROR: {error}")
    if not warnings:
        lines.append("- Warnings: none")
    else:
        for warning in warnings:
            lines.append(f"- WARNING: {warning}")
    lines.append("")
    return "\n".join(lines)


def write_report(path: str | Path, result: dict) -> None:
    Path(path).write_text(render_report(result), encoding="utf-8")
