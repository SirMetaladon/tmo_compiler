"""Walk a parsed VMF and collect solids, entities, visgroups, and bounds.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .placement import PLANE_RE
from .vmf_ast import VMFNode

BBox = tuple[float, float, float, float, float, float]


def parse_vec3(text: str | None) -> tuple[float, float, float] | None:
    if not text:
        return None
    parts = text.replace(",", " ").split()
    if len(parts) != 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def visgroup_map(nodes: list[VMFNode]) -> dict[str, str]:
    out: dict[str, str] = {}

    def walk(ns: list[VMFNode]) -> None:
        for node in ns:
            if node.name.lower() == "visgroup":
                vid = node.get("visgroupid")
                if vid:
                    out[vid] = node.get("name", "")
            walk(node.children)

    for node in nodes:
        if node.name.lower() == "visgroups":
            walk(node.children)
    return out


def editor_visgroup_ids(node: VMFNode) -> list[str]:
    editor = node.find_child("editor")
    if not editor:
        return []
    return editor.get_all("visgroupid")


def editor_visgroup_names(node: VMFNode, vg_names: dict[str, str]) -> list[str]:
    return [vg_names.get(vid, vid) for vid in editor_visgroup_ids(node)]


def solid_materials(solid: VMFNode) -> set[str]:
    mats: set[str] = set()
    for child in solid.children:
        if child.name.lower() == "side":
            mat = child.get("material")
            if mat:
                mats.add(mat.lower())
    return mats


def solid_has_displacement(solid: VMFNode) -> bool:
    for child in solid.children:
        if child.name.lower() == "side" and child.find_child("dispinfo"):
            return True
    return False


def solid_bounds(solid: VMFNode) -> BBox | None:
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for child in solid.children:
        if child.name.lower() != "side":
            continue
        plane = child.get("plane") or ""
        for match in PLANE_RE.finditer(plane):
            xs.append(float(match.group(1)))
            ys.append(float(match.group(2)))
            zs.append(float(match.group(3)))
        for vertices in child.find_children("vertices_plus"):
            for key, value in vertices.kvs:
                if key.lower() != "v":
                    continue
                vec = parse_vec3(value)
                if vec:
                    xs.append(vec[0])
                    ys.append(vec[1])
                    zs.append(vec[2])
        disp = child.find_child("dispinfo")
        if disp:
            _accumulate_disp_bounds(disp, xs, ys, zs)
    if not xs:
        return None
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def _accumulate_disp_bounds(disp: VMFNode, xs: list[float], ys: list[float], zs: list[float]) -> None:
    start = disp.get("startposition") or ""
    nums = start.strip("[] ").split()
    if len(nums) == 3:
        try:
            xs.append(float(nums[0]))
            ys.append(float(nums[1]))
            zs.append(float(nums[2]))
        except ValueError:
            pass
    # Elevation is along the displacement normal; a conservative Z pad uses
    # the largest absolute distance so QC can see content above a ceiling.
    distances = disp.find_child("distances")
    max_dist = 0.0
    if distances:
        for _, value in distances.kvs:
            for token in value.split():
                try:
                    max_dist = max(max_dist, abs(float(token)))
                except ValueError:
                    continue
    # Displacement offsets are local vectors, not world positions. Only the
    # start corner and a conservative elevation pad belong in the bounds.
    if len(nums) == 3 and max_dist:
        try:
            zs.append(float(nums[2]) + max_dist)
            zs.append(float(nums[2]) - max_dist)
        except ValueError:
            pass


def union_bbox(boxes: list[BBox]) -> BBox | None:
    if not boxes:
        return None
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        min(b[2] for b in boxes),
        max(b[3] for b in boxes),
        max(b[4] for b in boxes),
        max(b[5] for b in boxes),
    )


def bbox_size(box: BBox) -> tuple[float, float, float]:
    return (box[3] - box[0], box[4] - box[1], box[5] - box[2])


def bbox_center(box: BBox) -> tuple[float, float, float]:
    return ((box[0] + box[3]) / 2.0, (box[1] + box[4]) / 2.0, (box[2] + box[5]) / 2.0)


@dataclass
class SolidRef:
    node: VMFNode
    hidden: bool
    owner: str  # "world" or entity classname
    owner_node: VMFNode | None
    container: VMFNode  # world, hidden, entity, or entity hidden
    bbox: BBox | None
    materials: set[str]
    visgroups: list[str]
    has_displacement: bool
    solid_id: str | None


@dataclass
class EntityRef:
    node: VMFNode
    hidden: bool
    container: VMFNode | None  # top-level hidden node, or None if visible
    classname: str
    targetname: str | None
    model: str
    origin: tuple[float, float, float] | None
    angles: tuple[float, float, float] | None
    visgroups: list[str]
    bbox: BBox | None
    entity_id: str | None


@dataclass
class Inventory:
    nodes: list[VMFNode]
    visgroups: dict[str, str]
    solids: list[SolidRef] = field(default_factory=list)
    entities: list[EntityRef] = field(default_factory=list)
    world: VMFNode | None = None


def _entity_bbox(entity: VMFNode, origin: tuple[float, float, float] | None) -> BBox | None:
    boxes: list[BBox] = []
    for child in entity.children:
        if child.name.lower() == "solid":
            box = solid_bounds(child)
            if box:
                boxes.append(box)
        elif child.name.lower() == "hidden":
            for hidden_child in child.children:
                if hidden_child.name.lower() == "solid":
                    box = solid_bounds(hidden_child)
                    if box:
                        boxes.append(box)
    merged = union_bbox(boxes)
    if merged:
        return merged
    if origin:
        x, y, z = origin
        return (x, y, z, x, y, z)
    return None


def collect_inventory(nodes: list[VMFNode]) -> Inventory:
    vg_names = visgroup_map(nodes)
    inv = Inventory(nodes=nodes, visgroups=vg_names)

    def add_solid(
        solid: VMFNode,
        hidden: bool,
        owner: str,
        owner_node: VMFNode | None,
        container: VMFNode,
    ) -> None:
        inv.solids.append(
            SolidRef(
                node=solid,
                hidden=hidden,
                owner=owner,
                owner_node=owner_node,
                container=container,
                bbox=solid_bounds(solid),
                materials=solid_materials(solid),
                visgroups=editor_visgroup_names(solid, vg_names),
                has_displacement=solid_has_displacement(solid),
                solid_id=solid.get("id"),
            )
        )

    def add_entity(entity: VMFNode, hidden: bool, container: VMFNode | None) -> None:
        origin = parse_vec3(entity.get("origin"))
        angles = parse_vec3(entity.get("angles") or "0 0 0")
        inv.entities.append(
            EntityRef(
                node=entity,
                hidden=hidden,
                container=container,
                classname=(entity.get("classname") or "").lower(),
                targetname=entity.get("targetname"),
                model=entity.get("model") or "",
                origin=origin,
                angles=angles,
                visgroups=editor_visgroup_names(entity, vg_names),
                bbox=_entity_bbox(entity, origin),
                entity_id=entity.get("id"),
            )
        )
        for child in entity.children:
            if child.name.lower() == "solid":
                add_solid(child, hidden, (entity.get("classname") or "entity").lower(), entity, entity)
            elif child.name.lower() == "hidden":
                for hidden_child in child.children:
                    if hidden_child.name.lower() == "solid":
                        add_solid(
                            hidden_child,
                            True,
                            (entity.get("classname") or "entity").lower(),
                            entity,
                            child,
                        )

    for node in nodes:
        name = node.name.lower()
        if name == "world":
            inv.world = node
            for child in node.children:
                if child.name.lower() == "solid":
                    add_solid(child, False, "world", node, node)
                elif child.name.lower() == "hidden":
                    for hidden_child in child.children:
                        if hidden_child.name.lower() == "solid":
                            add_solid(hidden_child, True, "world", node, child)
        elif name == "entity":
            add_entity(node, False, None)
        elif name == "hidden":
            for child in node.children:
                if child.name.lower() == "entity":
                    add_entity(child, True, node)
                elif child.name.lower() == "solid":
                    add_solid(child, True, "world", None, node)

    return inv


def max_object_id(nodes: list[VMFNode]) -> int:
    highest = 1

    def walk(node: VMFNode) -> None:
        nonlocal highest
        for key in ("id", "visgroupid", "groupid"):
            for value in node.get_all(key):
                try:
                    highest = max(highest, int(value))
                except ValueError:
                    continue
        for child in node.children:
            walk(child)

    for node in nodes:
        walk(node)
    return highest


def yaw_forward(yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    return (math.cos(rad), math.sin(rad))


def cardinal_yaw(yaw_deg: float) -> int | None:
    snapped = int(round(yaw_deg / 90.0) * 90) % 360
    delta = abs((yaw_deg - snapped + 180.0) % 360.0 - 180.0)
    if delta > 1.0:
        return None
    return snapped


def cardinal_forward(yaw_deg: float) -> tuple[int, int] | None:
    snapped = cardinal_yaw(yaw_deg)
    if snapped is None:
        return None
    return {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[snapped]


_SAFE_TOKEN = re.compile(r"[^a-z0-9]+")


def module_slug(name: str) -> str:
    stem = name.lower()
    for prefix in ("tmodule_metaladon_", "tmodule_", "tmo_"):
        if stem.startswith(prefix):
            stem = stem[len(prefix) :]
            break
    stem = stem.replace(".vmf", "")
    stem = _SAFE_TOKEN.sub("_", stem).strip("_")
    return stem or "module"
