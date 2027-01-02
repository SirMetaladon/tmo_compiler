"""Joint mating: open shared shell faces, seal height steps, fill stub gaps.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

from onboarding.constants import DT_MODEL_TOKEN, DT_NEAR
from onboarding.gapfill import gap_needs_filler
from onboarding.inventory import (
    collect_inventory,
    editor_visgroup_ids,
    visgroup_map,
)
from onboarding.placement import IDAllocator, fmt_num
from onboarding.vmf_ast import VMFNode

from .brushes import make_box
from .catalog import Endpoint
from .constants import FACE_TOL, WALL_THICKNESS
from .geometry import cell_rect, rotate_outward, transform_rect
from .place import Joint, PlacedModule


def _visgroup_ids_named(nodes: list[VMFNode], names: set[str]) -> set[str]:
    wanted = {name.lower() for name in names}
    found: set[str] = set()
    mapping = visgroup_map(nodes)
    for vid, name in mapping.items():
        if name.lower() in wanted or any(name.lower().startswith(prefix) for prefix in wanted):
            found.add(vid)
    return found


def _node_in_visgroups(node: VMFNode, ids: set[str]) -> bool:
    return any(vid in ids for vid in editor_visgroup_ids(node))


def _remove_solids(nodes: list[VMFNode], doomed: set[int]) -> int:
    removed = 0

    def filter_children(parent: VMFNode) -> None:
        nonlocal removed
        kept = []
        for child in parent.children:
            if child.name.lower() == "solid" and id(child) in doomed:
                removed += 1
                continue
            if child.name.lower() == "hidden":
                filter_children(child)
            kept.append(child)
        parent.children = kept

    for node in nodes:
        if node.name.lower() == "world":
            filter_children(node)
        elif node.name.lower() == "hidden":
            filter_children(node)
    return removed


def _remove_entities(nodes: list[VMFNode], doomed: set[int]) -> int:
    removed = 0
    kept_top = []
    for node in nodes:
        if node.name.lower() == "entity" and id(node) in doomed:
            removed += 1
            continue
        if node.name.lower() == "hidden":
            new_children = []
            for child in node.children:
                if child.name.lower() == "entity" and id(child) in doomed:
                    removed += 1
                    continue
                new_children.append(child)
            node.children = new_children
        kept_top.append(node)
    nodes[:] = kept_top
    return removed


def _face_rect(
    placed: PlacedModule,
    endpoint: Endpoint,
) -> dict:
    """World rectangle of the cell face that holds this endpoint."""
    local = cell_rect(*endpoint.cell)
    world = transform_rect(local, placed.transform)
    outward = rotate_outward(endpoint.outward, placed.rot_z_deg)
    x0, y0, x1, y1 = world
    if outward == (1, 0):
        plane = x1
        span = (y0, y1)
        axis = "x"
    elif outward == (-1, 0):
        plane = x0
        span = (y0, y1)
        axis = "x"
    elif outward == (0, 1):
        plane = y1
        span = (x0, x1)
        axis = "y"
    else:
        plane = y0
        span = (x0, x1)
        axis = "y"
    return {
        "axis": axis,
        "plane": plane,
        "span": span,
        "outward": outward,
        "cell": world,
        "z": placed.cell_z,
    }


def _wall_on_face(bbox, face: dict) -> bool:
    x0, y0, z0, x1, y1, z1 = bbox
    axis = face["axis"]
    plane = face["plane"]
    span0, span1 = face["span"]
    if axis == "x":
        thin = (x1 - x0) <= 32.0
        near = min(abs(x0 - plane), abs(x1 - plane), abs((x0 + x1) / 2.0 - plane)) <= FACE_TOL
        overlap = min(y1, span1) - max(y0, span0)
    else:
        thin = (y1 - y0) <= 32.0
        near = min(abs(y0 - plane), abs(y1 - plane), abs((y0 + y1) / 2.0 - plane)) <= FACE_TOL
        overlap = min(x1, span1) - max(x0, span0)
    tall = (z1 - z0) >= 64.0
    return thin and near and overlap > 64.0 and tall


def _shell_ids_for_module(nodes: list[VMFNode], placed: PlacedModule) -> set[str]:
    parent = placed.visgroup_name.lower()
    mapping = visgroup_map(nodes)
    parent_ids = {vid for vid, name in mapping.items() if name.lower() == parent}
    # Child visgroups sit under the parent; collect every descendant id of that parent.
    descendants: set[str] = set()

    def walk(node: VMFNode, under: bool) -> None:
        if node.name.lower() == "visgroup":
            name = (node.get("name") or "").lower()
            vid = node.get("visgroupid")
            now = under or name == parent
            if now and vid:
                descendants.add(vid)
            for child in node.children:
                walk(child, now)
            return
        for child in node.children:
            walk(child, under)

    for node in nodes:
        walk(node, False)
    shell = {
        vid
        for vid, name in mapping.items()
        if vid in descendants and name.lower() == "tmo_shell"
    }
    return shell or descendants or parent_ids


def _cell_shell_z(inv, placed: PlacedModule, endpoint: Endpoint) -> tuple[float, float]:
    """Floor top and ceiling bottom of the joint cell, in world Z."""
    face = _face_rect(placed, endpoint)
    cell = face["cell"]
    floor_z = None
    ceil_z = None
    shell_ids = None
    for solid in inv.solids:
        if solid.hidden or solid.bbox is None:
            continue
        if "tmo_shell" not in {name.lower() for name in solid.visgroups}:
            continue
        x0, y0, z0, x1, y1, z1 = solid.bbox
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        if not (cell[0] - 32 <= cx <= cell[2] + 32 and cell[1] - 32 <= cy <= cell[3] + 32):
            continue
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        if dz <= 64.0 and dx >= 2000.0 and dy >= 2000.0:
            mats = solid.materials
            sky = any("toolsskybox" in mat for mat in mats)
            nodraw = any("nodraw" in mat for mat in mats)
            # Skybox lids often carry nodraw on the inner face. Floors are nodraw only.
            if nodraw and not sky:
                floor_z = z1 if floor_z is None else max(floor_z, z1)
            if sky:
                ceil_z = z0 if ceil_z is None else min(ceil_z, z0)
    if floor_z is None:
        floor_z = placed.cell_z[0]
    if ceil_z is None:
        ceil_z = placed.cell_z[1]
    return floor_z, ceil_z


def _ensure_seal_visgroup(nodes: list[VMFNode], id_alloc: IDAllocator) -> str:
    vis = None
    for node in nodes:
        if node.name.lower() == "visgroups":
            vis = node
            break
    if vis is None:
        vis = VMFNode(name="visgroups")
        nodes.insert(1, vis)
    for child in vis.children:
        if child.name.lower() == "visgroup" and (child.get("name") or "").lower() == "tmo_seal":
            return child.get("visgroupid") or ""
    vid = id_alloc.alloc_visgroup_id()
    vis.children.append(
        VMFNode(name="visgroup", kvs=[("name", "tmo_seal"), ("visgroupid", vid), ("color", "80 200 220")])
    )
    return vid


def _add_seal(world: VMFNode, brush: VMFNode) -> None:
    world.children.append(brush)


def _seal_interval(
    world: VMFNode,
    id_alloc: IDAllocator,
    vis_id: str,
    face: dict,
    span: tuple[float, float],
    z0: float,
    z1: float,
) -> VMFNode | None:
    if z1 - z0 < 1.0:
        return None
    a, b = span
    if b - a < 1.0:
        return None
    plane = face["plane"]
    half = WALL_THICKNESS / 2.0
    if face["axis"] == "x":
        mins = (plane - half, a, z0)
        maxs = (plane + half, b, z1)
    else:
        mins = (a, plane - half, z0)
        maxs = (b, plane + half, z1)
    brush = make_box(id_alloc, mins, maxs, visgroup_id=vis_id)
    _add_seal(world, brush)
    return brush


def mate_joints(
    nodes: list[VMFNode],
    placed: list[PlacedModule],
    joints: list[Joint],
    id_alloc: IDAllocator,
    *,
    bridge_double_track: bool = False,
    gap_filler_model: str = "",
) -> dict:
    log: list[str] = []
    errors: list[str] = []
    seals: list[dict] = []
    removed_walls: list[dict] = []
    gap_fills: list[str] = []
    dt_notes: list[str] = []

    world = next(node for node in nodes if node.name.lower() == "world")
    seal_vg = _ensure_seal_visgroup(nodes, id_alloc)
    inv = collect_inventory(nodes)

    for joint in joints:
        left = placed[joint.from_index]
        right = placed[joint.to_index]
        left_end = left.exit or left.entry
        right_end = right.entry
        left_face = _face_rect(left, left_end)
        right_face = _face_rect(right, right_end)
        left_shell = _shell_ids_for_module(nodes, left)
        right_shell = _shell_ids_for_module(nodes, right)

        doomed: set[int] = set()
        for solid in inv.solids:
            if solid.bbox is None:
                continue
            vg_ids = set(editor_visgroup_ids(solid.node))
            on_left = bool(vg_ids & left_shell) and _wall_on_face(solid.bbox, left_face)
            on_right = bool(vg_ids & right_shell) and _wall_on_face(solid.bbox, right_face)
            if on_left or on_right:
                doomed.add(id(solid.node))
                removed_walls.append(
                    {
                        "joint": joint.index,
                        "solid_id": solid.solid_id,
                        "module": left.module.name if on_left else right.module.name,
                        "bbox": [round(v, 3) for v in solid.bbox],
                    }
                )
        removed = _remove_solids(nodes, doomed)
        log.append(f"joint {joint.index}: removed {removed} shell wall brush(es) on the shared face")
        if removed == 0:
            log.append(
                f"joint {joint.index}: no tmo_shell wall brushes were on the shared face; "
                "the opening will be sealed from floor and ceiling heights"
            )

        # Refresh inventory after wall removal.
        inv = collect_inventory(nodes)
        left_floor, left_ceil = _cell_shell_z(inv, left, left_end)
        right_floor, right_ceil = _cell_shell_z(inv, right, right_end)

        # Shared opening uses the overlapping span of the two cell faces.
        if left_face["axis"] != right_face["axis"]:
            errors.append(f"joint {joint.index}: shared faces are not parallel")
            continue
        span_a = left_face["span"]
        span_b = right_face["span"]
        overlap = (max(span_a[0], span_b[0]), min(span_a[1], span_b[1]))
        union = (min(span_a[0], span_b[0]), max(span_a[1], span_b[1]))

        # Lateral mismatch: each face may stick past the other after a 16u endpoint offset.
        for face, span, floor_z, ceil_z, label in (
            (left_face, span_a, left_floor, left_ceil, left.module.name),
            (right_face, span_b, right_floor, right_ceil, right.module.name),
        ):
            for piece in ((span[0], overlap[0]), (overlap[1], span[1])):
                if piece[1] - piece[0] > 1.0:
                    brush = _seal_interval(world, id_alloc, seal_vg, face, piece, floor_z, ceil_z)
                    if brush:
                        seals.append(
                            {
                                "joint": joint.index,
                                "kind": "lateral",
                                "module": label,
                                "span": [round(piece[0], 3), round(piece[1], 3)],
                            }
                        )

        open_floor = max(left_floor, right_floor)
        open_ceil = min(left_ceil, right_ceil)
        if overlap[1] - overlap[0] > 1.0:
            if abs(left_floor - right_floor) > 1.0:
                brush = _seal_interval(
                    world,
                    id_alloc,
                    seal_vg,
                    left_face,
                    overlap,
                    min(left_floor, right_floor),
                    max(left_floor, right_floor),
                )
                if brush:
                    seals.append(
                        {
                            "joint": joint.index,
                            "kind": "floor_step",
                            "z": [round(min(left_floor, right_floor), 3), round(max(left_floor, right_floor), 3)],
                        }
                    )
            if abs(left_ceil - right_ceil) > 1.0:
                brush = _seal_interval(
                    world,
                    id_alloc,
                    seal_vg,
                    left_face,
                    overlap,
                    min(left_ceil, right_ceil),
                    max(left_ceil, right_ceil),
                )
                if brush:
                    seals.append(
                        {
                            "joint": joint.index,
                            "kind": "ceiling_step",
                            "z": [round(min(left_ceil, right_ceil), 3), round(max(left_ceil, right_ceil), 3)],
                        }
                    )
            if open_ceil - open_floor < 64.0:
                errors.append(
                    f"joint {joint.index}: opening height {open_ceil - open_floor:.1f}u is too small after sealing"
                )

        log.append(
            f"joint {joint.index}: floors {left_floor:.3f}/{right_floor:.3f} "
            f"ceilings {left_ceil:.3f}/{right_ceil:.3f}"
        )

        if joint.from_double_track and joint.to_double_track:
            if bridge_double_track:
                dt_notes.append(
                    _bridge_double_track(nodes, inv, left, right, left_end, right_end, joint, id_alloc)
                )
            else:
                dt_notes.append(
                    f"joint {joint.index}: both ends are double-track connectors; "
                    "bridge option is off, split switches kept"
                )

        for placed_mod, endpoint, label in (
            (left, left_end, left.module.name),
            (right, right_end, right.module.name),
        ):
            gap_fills.extend(
                _fill_joint_gap(nodes, placed_mod, endpoint, gap_filler_model, label, joint.index)
            )

        inv = collect_inventory(nodes)

    return {
        "log": log,
        "errors": errors,
        "seals": seals,
        "removed_walls": removed_walls,
        "gap_fills": gap_fills,
        "double_track": dt_notes,
    }


def _fill_joint_gap(
    nodes: list[VMFNode],
    placed: PlacedModule,
    endpoint: Endpoint,
    filler_model: str,
    module_name: str,
    joint_index: int,
) -> list[str]:
    notes: list[str] = []
    if not gap_needs_filler(endpoint.internal_gap):
        return notes
    if not filler_model:
        notes.append(
            f"TODO: joint {joint_index} {module_name} end {endpoint.label} has an "
            f"{endpoint.internal_gap:.3f}u stub gap; set gap_filler_model or TMO_GAP_FILLER_MODEL"
        )
        return notes
    if endpoint.origin is None or endpoint.outward is None:
        notes.append(f"joint {joint_index} {module_name}: cannot place filler, stub origin missing")
        return notes
    origin = placed.transform.apply_point(*endpoint.origin)
    outward = rotate_outward(endpoint.outward, placed.rot_z_deg)
    # Filler sits on the inner end of the 64-unit stub.
    inner = (
        origin[0] - 64.0 * outward[0] if endpoint.origin else origin[0],
        origin[1] - 64.0 * outward[1],
        origin[2],
    )
    # Track pieces extend opposite forward, so yaw points outward.
    yaw = {(1, 0): 0.0, (0, 1): 90.0, (-1, 0): 180.0, (0, -1): 270.0}[outward]
    next_id = id_alloc_next(nodes)
    entity = VMFNode(
        name="entity",
        kvs=[
            ("id", str(next_id)),
            ("classname", "prop_static"),
            ("model", filler_model),
            ("origin", f"{fmt_num(inner[0])} {fmt_num(inner[1])} {fmt_num(inner[2])}"),
            ("angles", f"0 {fmt_num(yaw)} 0"),
            ("solid", "6"),
        ],
        children=[VMFNode(name="editor", kvs=[("visgroupshown", "1"), ("visgroupautoshown", "1")])],
    )
    nodes.append(entity)
    notes.append(
        f"joint {joint_index}: filled {endpoint.internal_gap:.3f}u gap at {module_name} "
        f"end {endpoint.label} with {filler_model}"
    )
    return notes


def id_alloc_next(nodes: list[VMFNode]) -> int:
    from onboarding.inventory import max_object_id

    return max_object_id(nodes) + 1


def _bridge_double_track(
    nodes: list[VMFNode],
    inv,
    left: PlacedModule,
    right: PlacedModule,
    left_end: Endpoint,
    right_end: Endpoint,
    joint: Joint,
    id_alloc: IDAllocator,
) -> str:
    doomed: set[int] = set()
    origins = []
    for entity in inv.entities:
        model = (entity.model or "").lower()
        names = {name.lower() for name in entity.visgroups}
        is_dt = DT_MODEL_TOKEN in model or any(name.startswith("tmo_dtconn") for name in names)
        if not is_dt or entity.origin is None:
            continue
        for placed, endpoint in ((left, left_end), (right, right_end)):
            world = placed.transform.apply_point(*endpoint.pos)
            if math_dist(entity.origin, world) <= DT_NEAR + 64.0:
                doomed.add(id(entity.node))
                origins.append(entity.origin)
    removed = _remove_entities(nodes, doomed)
    if removed < 2:
        return (
            f"joint {joint.index}: bridge requested but found {removed} double-track "
            "connector(s); left remaining geometry in place"
        )
    # Bridge with a straight along the joint axis, centered on the joint.
    mid = joint.from_pos
    outward = joint.from_outward
    yaw = {(1, 0): 0.0, (0, 1): 90.0, (-1, 0): 180.0, (0, -1): 270.0}[outward]
    # Place a long straight whose origin sits on the joint; the model name is a
    # standard trakpak3 piece. Length is unknown without the model pack, so the
    # assembler records the bridge and uses a 256-unit straight as the default
    # connector piece.
    model = "models/trakpak3_rsg/straights/s0256_0fw_0pg_+0256x00000x0000.mdl"
    entity = VMFNode(
        name="entity",
        kvs=[
            ("id", id_alloc.alloc_object_id()),
            ("classname", "prop_static"),
            ("model", model),
            ("origin", f"{fmt_num(mid[0])} {fmt_num(mid[1])} {fmt_num(mid[2])}"),
            ("angles", f"0 {fmt_num(yaw)} 0"),
            ("solid", "6"),
        ],
        children=[VMFNode(name="editor", kvs=[("visgroupshown", "1"), ("visgroupautoshown", "1")])],
    )
    nodes.append(entity)
    return (
        f"joint {joint.index}: removed {removed} double-track split switches and "
        f"bridged with {model}"
    )


def math_dist(a, b) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5
