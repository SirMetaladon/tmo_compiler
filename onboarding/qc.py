"""QC check registry for TMO module onboarding.

TMO Project onboarding. Author: Metaladon.

Each problem found in one module becomes a check every module must pass.
Add a new check by writing a function and decorating it with @check.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .classify import Classification, has_sky
from .constants import (
    CELL_SIZE,
    CENTER_TOL,
    OUTSIDE_TOL,
    STUB_GAP_TOL,
    TEMP_OUTSIDE,
)
from .grid import ModuleFrame
from .inventory import Inventory, bbox_size, module_slug
from .stubs import EndpointAudit
from .trackgraph import check_reachability

CheckFn = Callable[["QCContext"], list["QCFinding"]]
CHECKS: list[tuple[str, CheckFn]] = []


@dataclass
class QCFinding:
    check: str
    severity: str  # error, warning, review
    message: str
    details: dict = field(default_factory=dict)


@dataclass
class QCContext:
    module_name: str
    inventory: Inventory
    classification: Classification
    frame: ModuleFrame
    endpoints: list[EndpointAudit]
    after_fix: bool = False
    reachability: object | None = None


def check(name: str) -> Callable[[CheckFn], CheckFn]:
    def decorator(fn: CheckFn) -> CheckFn:
        CHECKS.append((name, fn))
        return fn

    return decorator


def run_checks(ctx: QCContext) -> list[QCFinding]:
    findings: list[QCFinding] = []
    for name, fn in CHECKS:
        for finding in fn(ctx):
            if not finding.check:
                finding.check = name
            findings.append(finding)
    return findings


@check("shell_present")
def check_shell_present(ctx: QCContext) -> list[QCFinding]:
    walls = ctx.classification.solids_with_role("shell_wall")
    ceilings = ctx.classification.solids_with_role("shell_ceiling")
    floors = ctx.classification.solids_with_role("shell_floor")
    findings = []
    if not walls:
        findings.append(QCFinding("shell_present", "error", "no skybox walls classified"))
    if not ceilings:
        findings.append(QCFinding("shell_present", "error", "no skybox ceiling classified"))
    if not floors:
        findings.append(QCFinding("shell_present", "warning", "no nodraw cell floor classified"))
    return findings


@check("shell_multiple_of_4080")
def check_shell_multiple(ctx: QCContext) -> list[QCFinding]:
    if not ctx.frame.shell_bbox or not ctx.frame.shell_size:
        return [QCFinding("shell_multiple_of_4080", "error", "skybox shell bounds are missing")]
    sx, sy, _ = ctx.frame.shell_size
    findings = []
    for axis, size in (("X", sx), ("Y", sy)):
        nearest = round(size / CELL_SIZE) * CELL_SIZE
        err = size - nearest
        if abs(err) > 0.5:
            findings.append(
                QCFinding(
                    "shell_multiple_of_4080",
                    "error",
                    f"skybox shell is {size:.3f} deep in {axis}, not a multiple of 4080 (off by {err:.3f})",
                    {"axis": axis, "size": size, "error": err},
                )
            )
    return findings


@check("visible_ceiling_coverage")
def check_visible_ceiling(ctx: QCContext) -> list[QCFinding]:
    ceilings = ctx.classification.solids_with_role("shell_ceiling")
    if not ceilings:
        return [QCFinding("visible_ceiling_coverage", "error", "module has no skybox ceiling")]
    visible = [c for c in ceilings if not c.ref.hidden]
    if not visible:
        return [
            QCFinding(
                "visible_ceiling_coverage",
                "error",
                "skybox ceiling exists but every ceiling brush is hidden",
                {"hidden_ceilings": len(ceilings)},
            )
        ]
    if ctx.frame.cells and len(visible) < len(ctx.frame.cells):
        return [
            QCFinding(
                "visible_ceiling_coverage",
                "warning",
                f"visible ceiling brushes ({len(visible)}) are fewer than occupied cells ({len(ctx.frame.cells)})",
            )
        ]
    return []


@check("content_above_ceiling")
def check_content_above_ceiling(ctx: QCContext) -> list[QCFinding]:
    ceilings = [c.ref.bbox for c in ctx.classification.solids_with_role("shell_ceiling") if c.ref.bbox]
    if not ceilings:
        return []
    findings = []
    for solid in ctx.inventory.solids:
        if solid.bbox is None or has_sky(solid.materials):
            continue
        # Compare against the lowest ceiling top that overlaps this solid in XY,
        # falling back to the global ceiling top.
        top = _ceiling_top_for(solid.bbox, ceilings)
        if top is None:
            continue
        overflow = solid.bbox[5] - top
        if overflow > 1.0:
            findings.append(
                QCFinding(
                    "content_above_ceiling",
                    "review",
                    f"brush id {solid.solid_id} extends {overflow:.1f}u above the ceiling",
                    {"solid_id": solid.solid_id, "overflow": overflow},
                )
            )
    for entity in ctx.inventory.entities:
        if entity.bbox is None:
            continue
        top = _ceiling_top_for(entity.bbox, ceilings)
        if top is None:
            continue
        overflow = entity.bbox[5] - top
        if overflow > 1.0:
            role = next(
                (item.role for item in ctx.classification.entities if item.ref.entity_id == entity.entity_id),
                "content",
            )
            severity = "info" if role == "mover" else "review"
            findings.append(
                QCFinding(
                    "content_above_ceiling",
                    severity,
                    f"{entity.classname} id {entity.entity_id} extends {overflow:.1f}u above the ceiling",
                    {"entity_id": entity.entity_id, "overflow": overflow, "role": role},
                )
            )
    return findings


def _ceiling_top_for(box, ceilings) -> float | None:
    overlapping = []
    for ceil in ceilings:
        if box[3] < ceil[0] or box[0] > ceil[3] or box[4] < ceil[1] or box[1] > ceil[4]:
            continue
        overlapping.append(ceil[5])
    if overlapping:
        return max(overlapping)
    return max(c[5] for c in ceilings)


@check("scenery_outside_box")
def check_scenery_outside(ctx: QCContext) -> list[QCFinding]:
    if not ctx.frame.frame_bbox:
        return []
    x0, y0, _, x1, y1, _ = ctx.frame.frame_bbox
    findings = []
    for item in ctx.classification.solids:
        if item.role.startswith("shell") or item.ref.bbox is None:
            continue
        box = item.ref.bbox
        overflow = max(x0 - box[0], y0 - box[1], box[3] - x1, box[4] - y1, 0.0)
        if overflow > OUTSIDE_TOL:
            findings.append(
                QCFinding(
                    "scenery_outside_box",
                    "review",
                    f"{item.role} brush id {item.ref.solid_id} extends {overflow:.1f}u outside the cell frame",
                    {"solid_id": item.ref.solid_id, "overflow": overflow, "role": item.role},
                )
            )
    for entity in ctx.inventory.entities:
        origin = entity.origin
        if origin is None:
            continue
        overflow = max(x0 - origin[0], y0 - origin[1], origin[0] - x1, origin[1] - y1, 0.0)
        if overflow > OUTSIDE_TOL:
            role = next(
                (item.role for item in ctx.classification.entities if item.ref.entity_id == entity.entity_id),
                "content",
            )
            if role == "mover":
                findings.append(
                    QCFinding(
                        "scenery_outside_box",
                        "info",
                        f"intentional mover {entity.classname} id {entity.entity_id} origin is {overflow:.1f}u outside the cell frame",
                        {"entity_id": entity.entity_id, "overflow": overflow, "role": role},
                    )
                )
                continue
            findings.append(
                QCFinding(
                    "scenery_outside_box",
                    "review",
                    f"{entity.classname} id {entity.entity_id} origin is {overflow:.1f}u outside the cell frame",
                    {"entity_id": entity.entity_id, "overflow": overflow},
                )
            )
    return findings


@check("temporary_blocks")
def check_temporary_blocks(ctx: QCContext) -> list[QCFinding]:
    if not ctx.frame.frame_bbox:
        return []
    x0, y0, _, x1, y1, _ = ctx.frame.frame_bbox
    findings = []
    for item in ctx.classification.solids:
        if item.ref.bbox is None or item.role.startswith("shell"):
            continue
        box = item.ref.bbox
        overflow = max(x0 - box[0], y0 - box[1], box[3] - x1, box[4] - y1, 0.0)
        dx, dy, dz = bbox_size(box)
        measure = any("dev_measure" in mat for mat in item.ref.materials)
        temporary = item.role == "temp_candidate" or measure
        large = max(dx, dy) >= 512.0 or measure
        if temporary and overflow >= TEMP_OUTSIDE and large:
            findings.append(
                QCFinding(
                    "temporary_blocks",
                    "review",
                    f"temporary extension block id {item.ref.solid_id} sticks {overflow:.1f}u outside the cell",
                    {"solid_id": item.ref.solid_id, "overflow": overflow, "size": [dx, dy, dz]},
                )
            )
    return findings


@check("endpoints_present")
def check_endpoints_present(ctx: QCContext) -> list[QCFinding]:
    if not ctx.endpoints:
        return [QCFinding("endpoints_present", "error", "no mainline end stubs classified")]
    return []


@check("endpoint_centered")
def check_endpoint_centered(ctx: QCContext) -> list[QCFinding]:
    findings = []
    for ep in ctx.endpoints:
        if ep.along_edge_offset is not None and ep.along_edge_offset > CENTER_TOL:
            findings.append(
                QCFinding(
                    "endpoint_centered",
                    "error",
                    f"endpoint {ep.label} is {ep.along_edge_offset:.3f}u off the cell-edge center",
                    {"endpoint": ep.label, "offset": ep.along_edge_offset, "side": ep.side},
                )
            )
        if ep.plane_offset is not None and ep.plane_offset > 1.0:
            findings.append(
                QCFinding(
                    "endpoint_centered",
                    "error",
                    f"endpoint {ep.label} midpoint is {ep.plane_offset:.3f}u off the cell boundary",
                    {"endpoint": ep.label, "plane_offset": ep.plane_offset},
                )
            )
    # When the raw skybox is oversized, an endpoint can sit on the snapped
    # cell frame and still be inset from the authored shell.
    shell = ctx.frame.shell_bbox
    frame_box = ctx.frame.frame_bbox
    if shell and frame_box:
        for ep in ctx.endpoints:
            if not ep.outward:
                continue
            if ep.outward[0] > 0:
                shell_edge, frame_edge = shell[3], frame_box[3]
                inset = shell_edge - ep.midpoint[0]
            elif ep.outward[0] < 0:
                shell_edge, frame_edge = shell[0], frame_box[0]
                inset = ep.midpoint[0] - shell_edge
            elif ep.outward[1] > 0:
                shell_edge, frame_edge = shell[4], frame_box[4]
                inset = shell_edge - ep.midpoint[1]
            else:
                shell_edge, frame_edge = shell[1], frame_box[1]
                inset = ep.midpoint[1] - shell_edge
            shell_oversize = abs(shell_edge - frame_edge) > 1.0
            if shell_oversize and inset > 1.0:
                findings.append(
                    QCFinding(
                        "endpoint_centered",
                        "error",
                        f"endpoint {ep.label} midpoint is {inset:.3f}u inside the raw skybox shell",
                        {"endpoint": ep.label, "shell_inset": inset},
                    )
                )
    return findings


@check("endpoint_gap")
def check_endpoint_gap(ctx: QCContext) -> list[QCFinding]:
    findings = []
    for ep in ctx.endpoints:
        if ep.internal_gap is None:
            findings.append(
                QCFinding(
                    "endpoint_gap",
                    "review",
                    f"endpoint {ep.label} has no measurable gap to internal track",
                    {"endpoint": ep.label},
                )
            )
        elif ep.internal_gap > STUB_GAP_TOL:
            findings.append(
                QCFinding(
                    "endpoint_gap",
                    "error",
                    f"endpoint {ep.label} has a {ep.internal_gap:.3f}u gap to internal track",
                    {"endpoint": ep.label, "gap": ep.internal_gap},
                )
            )
    return findings


@check("endpoint_visible")
def check_endpoint_visible(ctx: QCContext) -> list[QCFinding]:
    findings = []
    for ep in ctx.endpoints:
        if ep.hidden:
            findings.append(
                QCFinding(
                    "endpoint_visible",
                    "error",
                    f"endpoint {ep.label} stub is hidden",
                    {"endpoint": ep.label, "entity_id": ep.entity_id},
                )
            )
    return findings


@check("endpoint_grouping")
def check_endpoint_grouping(ctx: QCContext) -> list[QCFinding]:
    findings = []
    sources = {ep.source for ep in ctx.endpoints}
    if "boundary_s0064" in sources:
        findings.append(
            QCFinding(
                "endpoint_grouping",
                "warning",
                "one or more end stubs were found by boundary fallback rather than an end visgroup",
            )
        )
    groups = {tuple(sorted(v.lower() for v in ep.visgroups)) for ep in ctx.endpoints}
    if len(groups) > 1:
        findings.append(
            QCFinding(
                "endpoint_grouping",
                "warning",
                "end stubs are not grouped consistently",
                {"groups": [list(g) for g in groups]},
            )
        )
    return findings


@check("environment_entities")
def check_environment_entities(ctx: QCContext) -> list[QCFinding]:
    env = ctx.classification.entities_with_role("env")
    if not env:
        return []
    visible = [e for e in env if not e.ref.hidden]
    names = sorted({e.ref.classname for e in env})
    severity = "warning" if visible else "review"
    return [
        QCFinding(
            "environment_entities",
            severity,
            f"module contains environment entities: {', '.join(names)}",
            {"count": len(env), "visible": len(visible), "classnames": names},
        )
    ]


@check("unprefixed_names")
def check_unprefixed_names(ctx: QCContext) -> list[QCFinding]:
    slug = module_slug(ctx.module_name)
    findings = []
    generic = []
    for entity in ctx.inventory.entities:
        name = entity.targetname
        if not name:
            continue
        lowered = name.lower()
        if lowered.startswith("tmo_") or slug[:4] in lowered or lowered.startswith(slug):
            continue
        generic.append(name)
    if generic:
        findings.append(
            QCFinding(
                "unprefixed_names",
                "warning",
                f"{len(generic)} entity names are generic or unprefixed",
                {"examples": generic[:12], "count": len(generic)},
            )
        )
    return findings


@check("unclassified_boundary")
def check_unclassified_boundary(ctx: QCContext) -> list[QCFinding]:
    if not ctx.frame.frame_bbox:
        return []
    x0, y0, _, x1, y1, _ = ctx.frame.frame_bbox
    findings = []
    for item in ctx.classification.solids:
        if item.role != "unclassified" or item.ref.bbox is None:
            continue
        box = item.ref.bbox
        near = (
            abs(box[0] - x0) <= 64
            or abs(box[3] - x1) <= 64
            or abs(box[1] - y0) <= 64
            or abs(box[4] - y1) <= 64
        )
        if near:
            findings.append(
                QCFinding(
                    "unclassified_boundary",
                    "review",
                    f"unclassified brush id {item.ref.solid_id} sits near the module boundary",
                    {"solid_id": item.ref.solid_id},
                )
            )
    return findings


@check("double_track_recorded")
def check_double_track(ctx: QCContext) -> list[QCFinding]:
    # Informational: presence is recorded on the endpoint, not a failure.
    return []


@check("end_reachability")
def check_end_reachability(ctx: QCContext) -> list[QCFinding]:
    report = ctx.reachability or check_reachability(ctx.inventory, ctx.endpoints)
    findings = []
    for pair in report.pairs:
        if pair.status == "PASS":
            severity = "info"
        elif pair.status == "N/A":
            severity = "info"
        elif pair.status == "UNKNOWN":
            severity = "review"
        else:
            severity = "error"
        findings.append(
            QCFinding(
                "end_reachability",
                severity,
                f"{pair.start}-{pair.end}: {pair.status}: {pair.reason}",
                {"start": pair.start, "end": pair.end, "status": pair.status},
            )
        )
    return findings


@check("intentional_movers")
def check_intentional_movers(ctx: QCContext) -> list[QCFinding]:
    movers = ctx.classification.entities_with_role("mover")
    if not movers:
        return []
    names = sorted({item.ref.classname for item in movers})
    return [
        QCFinding(
            "intentional_movers",
            "info",
            f"kept {len(movers)} moving, teleport, or path entities: {', '.join(names)}",
            {"count": len(movers), "classnames": names},
        )
    ]
