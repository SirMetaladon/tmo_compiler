"""Post-assembly checks: IDs, Source limits, world bounds, leak risk.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

from collections import Counter

from onboarding.inventory import collect_inventory, solid_bounds
from onboarding.vmf_ast import VMFNode, parse_vmf_file

from .constants import (
    COVER_TOL,
    LIMIT_BRUSHES,
    LIMIT_DISPS,
    LIMIT_EDICTS_RUNTIME,
    LIMIT_ENTITIES_VBSP,
    LIMIT_SIDES,
    WORLD_LIMIT,
)
from .place import PlacedModule


def _count_ids(nodes: list[VMFNode]) -> dict[str, list[str]]:
    solid_ids: Counter[str] = Counter()
    side_ids: Counter[str] = Counter()
    entity_ids: Counter[str] = Counter()
    group_ids: Counter[str] = Counter()
    visgroup_ids: Counter[str] = Counter()

    def walk_vg(node: VMFNode) -> None:
        if node.name.lower() == "visgroup":
            vid = node.get("visgroupid")
            if vid:
                visgroup_ids[vid] += 1
        for child in node.children:
            walk_vg(child)

    def walk_solid(solid: VMFNode) -> None:
        sid = solid.get("id")
        if sid:
            solid_ids[sid] += 1
        for child in solid.children:
            if child.name.lower() == "side":
                sdid = child.get("id")
                if sdid:
                    side_ids[sdid] += 1

    for node in nodes:
        nl = node.name.lower()
        if nl == "visgroups":
            walk_vg(node)
        elif nl == "world":
            for child in node.children:
                cl = child.name.lower()
                if cl == "solid":
                    walk_solid(child)
                elif cl == "group":
                    gid = child.get("id")
                    if gid:
                        group_ids[gid] += 1
                elif cl == "hidden":
                    for hidden in child.children:
                        if hidden.name.lower() == "solid":
                            walk_solid(hidden)
        elif nl == "entity":
            eid = node.get("id")
            if eid:
                entity_ids[eid] += 1
            for child in node.children:
                if child.name.lower() == "solid":
                    walk_solid(child)
                elif child.name.lower() == "hidden":
                    for hidden in child.children:
                        if hidden.name.lower() == "solid":
                            walk_solid(hidden)
        elif nl == "hidden":
            for child in node.children:
                if child.name.lower() == "entity":
                    eid = child.get("id")
                    if eid:
                        entity_ids[eid] += 1

    def dups(counter: Counter[str]) -> list[str]:
        return sorted(key for key, value in counter.items() if value > 1)

    return {
        "solids": dups(solid_ids),
        "sides": dups(side_ids),
        "entities": dups(entity_ids),
        "groups": dups(group_ids),
        "visgroups": dups(visgroup_ids),
    }


def measure_limits(nodes: list[VMFNode]) -> dict:
    brushes = 0
    sides = 0
    disps = 0
    entities = 0
    edicts = 0
    gmin = [1e12, 1e12, 1e12]
    gmax = [-1e12, -1e12, -1e12]

    def absorb_box(box) -> None:
        if not box:
            return
        for i, value in enumerate(box[:3]):
            gmin[i] = min(gmin[i], value)
        for i, value in enumerate(box[3:]):
            gmax[i] = max(gmax[i], value)

    def walk_solid(solid: VMFNode, hidden: bool) -> None:
        nonlocal brushes, sides, disps
        if not hidden:
            brushes += 1
        for child in solid.children:
            if child.name.lower() == "side":
                sides += 1
                if child.find_child("dispinfo") and not hidden:
                    disps += 1
        if not hidden:
            absorb_box(solid_bounds(solid))

    for node in nodes:
        nl = node.name.lower()
        if nl == "world":
            for child in node.children:
                if child.name.lower() == "solid":
                    walk_solid(child, False)
                elif child.name.lower() == "hidden":
                    for hidden in child.children:
                        if hidden.name.lower() == "solid":
                            walk_solid(hidden, True)
        elif nl == "entity":
            entities += 1
            classname = (node.get("classname") or "").lower()
            if classname not in ("prop_static", "func_detail"):
                edicts += 1
            origin = node.get("origin")
            if origin:
                parts = origin.split()
                if len(parts) == 3:
                    for i, value in enumerate(float(p) for p in parts):
                        gmin[i] = min(gmin[i], value)
                        gmax[i] = max(gmax[i], value)
            for child in node.children:
                if child.name.lower() == "solid":
                    walk_solid(child, False)
        elif nl == "hidden":
            for child in node.children:
                if child.name.lower() == "entity":
                    entities += 1

    fits = all(abs(value) <= WORLD_LIMIT for value in (*gmin, *gmax))
    return {
        "brushes": brushes,
        "sides": sides,
        "displacements": disps,
        "entities": entities,
        "edicts": edicts,
        "bounds": {"min": gmin, "max": gmax},
        "fits_16384": fits,
        "limits": {
            "brushes": LIMIT_BRUSHES,
            "sides": LIMIT_SIDES,
            "displacements": LIMIT_DISPS,
            "entities": LIMIT_ENTITIES_VBSP,
            "edicts": LIMIT_EDICTS_RUNTIME,
            "world": WORLD_LIMIT,
        },
    }


def _covers_face(solids, axis: str, plane: float, span: tuple[float, float], z0: float, z1: float) -> bool:
    """True when shell brushes cover the face rectangle, allowing small gaps."""
    needed = span[1] - span[0]
    if needed <= COVER_TOL or z1 - z0 <= COVER_TOL:
        return True
    covered_span = 0.0
    # Sample the face at a few heights and along the span.
    samples_ok = 0
    samples = 0
    steps = 8
    for i in range(steps):
        t = (i + 0.5) / steps
        along = span[0] + t * needed
        for zf in (0.2, 0.5, 0.8):
            z = z0 + zf * (z1 - z0)
            samples += 1
            hit = False
            for box in solids:
                x0, y0, bz0, x1, y1, bz1 = box
                if not (bz0 - COVER_TOL <= z <= bz1 + COVER_TOL):
                    continue
                if axis == "x":
                    if x0 - COVER_TOL <= plane <= x1 + COVER_TOL and y0 - COVER_TOL <= along <= y1 + COVER_TOL:
                        hit = True
                        break
                else:
                    if y0 - COVER_TOL <= plane <= y1 + COVER_TOL and x0 - COVER_TOL <= along <= x1 + COVER_TOL:
                        hit = True
                        break
            if hit:
                samples_ok += 1
    return samples_ok >= samples * 0.75


def _cell_shell_heights(shell_solids, rect) -> tuple[float | None, float | None]:
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    floor_z = None
    ceil_z = None
    for solid in shell_solids:
        bx0, by0, bz0, bx1, by1, bz1 = solid.bbox
        if not (bx0 - 32 <= cx <= bx1 + 32 and by0 - 32 <= cy <= by1 + 32):
            continue
        dx, dy, dz = bx1 - bx0, by1 - by0, bz1 - bz0
        if dz > 64.0 or dx < 2000.0 or dy < 2000.0:
            continue
        sky = any("toolsskybox" in mat for mat in solid.materials)
        nodraw = any("nodraw" in mat for mat in solid.materials)
        if nodraw and not sky:
            floor_z = bz1 if floor_z is None else max(floor_z, bz1)
        if sky:
            ceil_z = bz0 if ceil_z is None else min(ceil_z, bz0)
    return floor_z, ceil_z


def leak_check(nodes: list[VMFNode], placed: list[PlacedModule], joints) -> dict:
    inv = collect_inventory(nodes)
    shell_solids = []
    shell_boxes = []
    for solid in inv.solids:
        if solid.hidden or solid.bbox is None:
            continue
        names = {name.lower() for name in solid.visgroups}
        if "tmo_shell" in names or "tmo_seal" in names:
            shell_solids.append(solid)
            shell_boxes.append(solid.bbox)

    occupied = []
    for item in placed:
        for rect in item.occupied_cells:
            floor_z, ceil_z = _cell_shell_heights(shell_solids, rect)
            occupied.append(
                {
                    "module": item.module.name,
                    "rect": rect,
                    "floor": item.cell_z[0] if floor_z is None else floor_z,
                    "ceil": item.cell_z[1] if ceil_z is None else ceil_z,
                }
            )

    def neighbor_covers(rect, axis, plane, span) -> bool:
        for other in occupied:
            other_rect = other["rect"]
            if other_rect == rect:
                continue
            if axis == "x":
                neighbor = abs(other_rect[0] - plane) <= 32.0 or abs(other_rect[2] - plane) <= 32.0
                overlap = min(span[1], other_rect[3]) - max(span[0], other_rect[1])
            else:
                neighbor = abs(other_rect[1] - plane) <= 32.0 or abs(other_rect[3] - plane) <= 32.0
                overlap = min(span[1], other_rect[2]) - max(span[0], other_rect[0])
            if neighbor and overlap > 64.0:
                return True
        return False

    openings = []
    for cell in occupied:
        x0, y0, x1, y1 = cell["rect"]
        z0, z1 = cell["floor"], cell["ceil"]
        faces = (
            ("x", x1, (y0, y1), (1, 0)),
            ("x", x0, (y0, y1), (-1, 0)),
            ("y", y1, (x0, x1), (0, 1)),
            ("y", y0, (x0, x1), (0, -1)),
        )
        for axis, plane, span, outward in faces:
            if neighbor_covers(cell["rect"], axis, plane, span):
                continue
            if not _covers_face(shell_boxes, axis, plane, span, z0 + 8.0, z1 - 8.0):
                openings.append(
                    {
                        "module": cell["module"],
                        "face": outward,
                        "plane": round(plane, 3),
                        "span": [round(span[0], 3), round(span[1], 3)],
                        "z": [round(z0, 3), round(z1, 3)],
                    }
                )
        if not _covers_slab(shell_boxes, cell["rect"], z0):
            openings.append(
                {
                    "module": cell["module"],
                    "face": "floor",
                    "cell": [round(v, 3) for v in cell["rect"]],
                }
            )
        if not _covers_slab(shell_boxes, cell["rect"], z1):
            openings.append(
                {
                    "module": cell["module"],
                    "face": "ceiling",
                    "cell": [round(v, 3) for v in cell["rect"]],
                }
            )

    # Joint faces are allowed to be open between modules. Height-step seals are
    # checked by looking for tmo_seal brushes when neighbour floors or ceilings differ.
    for joint in joints:
        left = occupied_for_joint(occupied, placed[joint.from_index], placed[joint.from_index].exit or placed[joint.from_index].entry)
        right = occupied_for_joint(occupied, placed[joint.to_index], placed[joint.to_index].entry)
        if left is None or right is None:
            continue
        if abs(left["floor"] - right["floor"]) > 1.0 or abs(left["ceil"] - right["ceil"]) > 1.0:
            if not any("tmo_seal" in {n.lower() for n in solid.visgroups} for solid in shell_solids):
                openings.append({"joint": joint.index, "face": "height_step", "reason": "no sealing brushes"})

    return {
        "openings": openings,
        "leak_risk": bool(openings),
        "shell_brushes_considered": len(shell_boxes),
    }


def occupied_for_joint(occupied, placed_mod, endpoint):
    from .geometry import cell_rect, transform_rect

    target = transform_rect(cell_rect(*endpoint.cell), placed_mod.transform)
    for cell in occupied:
        if cell["module"] != placed_mod.module.name:
            continue
        rect = cell["rect"]
        if abs(rect[0] - target[0]) < 2.0 and abs(rect[1] - target[1]) < 2.0:
            return cell
    return None


def _covers_slab(boxes, rect, z_edge: float) -> bool:
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    for box in boxes:
        bx0, by0, bz0, bx1, by1, bz1 = box
        if bx0 - 32 <= cx <= bx1 + 32 and by0 - 32 <= cy <= by1 + 32:
            if bz0 - 32 <= z_edge <= bz1 + 32:
                return True
    return False


def validate_assembly(vmf_path, placed: list[PlacedModule], joints) -> dict:
    nodes = parse_vmf_file(vmf_path)
    ids = _count_ids(nodes)
    limits = measure_limits(nodes)
    leaks = leak_check(nodes, placed, joints)
    dup_count = sum(len(v) for v in ids.values())
    errors = []
    if dup_count:
        errors.append(f"duplicate IDs: {dup_count}")
    if not limits["fits_16384"]:
        b = limits["bounds"]
        errors.append(
            f"map exceeds +/-{WORLD_LIMIT:.0f}: "
            f"X[{b['min'][0]:.1f},{b['max'][0]:.1f}] "
            f"Y[{b['min'][1]:.1f},{b['max'][1]:.1f}] "
            f"Z[{b['min'][2]:.1f},{b['max'][2]:.1f}]"
        )
    if limits["brushes"] > LIMIT_BRUSHES:
        errors.append(f"brush count {limits['brushes']} exceeds {LIMIT_BRUSHES}")
    if limits["sides"] > LIMIT_SIDES:
        errors.append(f"side count {limits['sides']} exceeds {LIMIT_SIDES}")
    if limits["displacements"] > LIMIT_DISPS:
        errors.append(f"displacement count {limits['displacements']} exceeds {LIMIT_DISPS}")
    if leaks["leak_risk"]:
        errors.append(f"leak-risk openings: {len(leaks['openings'])}")
    return {
        "duplicate_ids": ids,
        "duplicate_id_count": dup_count,
        "limits": limits,
        "leaks": leaks,
        "errors": errors,
    }
