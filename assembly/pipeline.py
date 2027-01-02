"""Assemble a TMO route into one VMF.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

import json
from pathlib import Path

from onboarding.vmf_ast import write_vmf_file

from .catalog import load_module
from .constants import TOOL_VERSION
from .joints import mate_joints
from .merge import merge_modules
from .place import solve_placement
from .report import write_report
from .route import RouteError, load_route
from .validate import validate_assembly


def _refuse_overwrite(output_vmf: Path, inputs: list[Path]) -> None:
    resolved = output_vmf.resolve()
    for path in inputs:
        if path.resolve() == resolved:
            raise RouteError(f"refusing to overwrite input VMF: {path}")


def assemble_route(
    route_path: str | Path,
    *,
    onboarded_dir: str | Path | None,
    output_dir: str | Path,
    vertical_clearance: float = 115.0,
    gap_filler_model: str = "",
    bridge_double_track: bool = False,
    output_stem: str | None = None,
) -> dict:
    route = load_route(route_path)
    onboarded = Path(onboarded_dir) if onboarded_dir else None
    modules = [load_module(step.module, onboarded) for step in route.steps]
    plan = solve_placement(route, modules, vertical_clearance)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = output_stem or Path(route_path).stem
    output_vmf = out_dir / f"{stem}.vmf"
    report_md = out_dir / f"{stem}.assembly.md"
    report_json = out_dir / f"{stem}.assembly.json"
    _refuse_overwrite(output_vmf, [module.vmf_path for module in modules])

    nodes, meta = merge_modules(plan.modules)
    mating = mate_joints(
        nodes,
        plan.modules,
        plan.joints,
        meta["id_alloc"],
        bridge_double_track=bridge_double_track,
        gap_filler_model=gap_filler_model,
    )
    write_vmf_file(output_vmf, nodes)
    validation = validate_assembly(output_vmf, plan.modules, plan.joints)

    errors = list(plan.errors) + list(mating.get("errors") or []) + list(validation.get("errors") or [])
    warnings = list(plan.warnings)
    for note in mating.get("gap_fills") or []:
        if note.startswith("TODO"):
            warnings.append(note)

    result = {
        "schema": "tmo-assembly-report/1",
        "project": "TMO",
        "author": "Metaladon",
        "tool_version": TOOL_VERSION,
        "route": str(route_path),
        "output_vmf": str(output_vmf),
        "vertical_clearance": vertical_clearance,
        "bridge_double_track": bridge_double_track,
        "gap_filler_model": gap_filler_model,
        "modules": [
            {
                "index": item.index,
                "name": item.module.name,
                "slug": item.module.slug,
                "entry": item.entry.label,
                "exit": item.exit.label if item.exit else None,
                "rot_z_deg": item.rot_z_deg,
                "translation": list(item.translation),
                "entry_world": list(item.entry_world),
                "exit_world": list(item.exit_world) if item.exit_world else None,
                "vmf": str(item.module.vmf_path),
                "manifest": str(item.module.manifest_path),
            }
            for item in plan.modules
        ],
        "joints": [
            {
                "index": joint.index,
                "from_module": plan.modules[joint.from_index].module.name,
                "to_module": plan.modules[joint.to_index].module.name,
                "from_end": joint.from_end,
                "to_end": joint.to_end,
                "from_pos": list(joint.from_pos),
                "to_pos": list(joint.to_pos),
                "delta": list(joint.delta),
                "distance": round(joint.distance, 6),
                "normals_opposite": joint.normals_opposite,
                "from_double_track": joint.from_double_track,
                "to_double_track": joint.to_double_track,
            }
            for joint in plan.joints
        ],
        "mating": mating,
        "kept_env_entities": meta["kept_env_entities"],
        "stripped_env_entities": meta["stripped_env_entities"],
        "validation": validation,
        "errors": errors,
        "warnings": warnings,
        "report": str(report_md),
        "report_json": str(report_json),
    }
    write_report(report_md, result)
    report_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result
