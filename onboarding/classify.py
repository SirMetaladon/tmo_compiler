"""Rule-based classification of TMO module objects.

TMO Project onboarding. Author: Metaladon.

Classification uses texture, geometry, and position. Items that sit near a
module boundary but match no rule are left unclassified and reported.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import (
    END_VISGROUP_NAMES,
    ENV_CLASSNAMES,
    MOVER_CLASSNAMES,
    NODRAW_MATERIAL,
    SKY_MATERIAL,
    SLAB_MIN_XY,
    STUB_MODEL_TOKEN,
    DT_MODEL_TOKEN,
    TEMP_VISGROUP_NAMES,
    THIN_MAX,
    THIN_MIN,
    TRACK_MODEL_TOKEN,
)
from .inventory import BBox, EntityRef, Inventory, SolidRef, bbox_size


def _vg_lower(names: list[str]) -> set[str]:
    return {n.strip().lower() for n in names if n}


def is_end_visgroup(names: list[str]) -> bool:
    lowered = _vg_lower(names)
    if lowered & END_VISGROUP_NAMES:
        return True
    return any(name.startswith("endstub") or name.startswith("endtrack") for name in lowered)


def is_temp_visgroup(names: list[str]) -> bool:
    return bool(_vg_lower(names) & TEMP_VISGROUP_NAMES)


def has_sky(materials: set[str]) -> bool:
    return any(SKY_MATERIAL in mat for mat in materials)


def has_nodraw(materials: set[str]) -> bool:
    return any(NODRAW_MATERIAL in mat for mat in materials)


def thin_axis(box: BBox) -> str | None:
    dx, dy, dz = bbox_size(box)
    dims = (("x", dx), ("y", dy), ("z", dz))
    thin = [axis for axis, size in dims if THIN_MIN <= size <= THIN_MAX]
    if len(thin) == 1:
        return thin[0]
    return None


def is_cell_slab(box: BBox) -> bool:
    dx, dy, dz = bbox_size(box)
    return dz <= 64.0 and dx >= SLAB_MIN_XY and dy >= SLAB_MIN_XY


def is_grid_slab(box: BBox, cell_size: float = 4080.0, tol: float = 32.0) -> bool:
    """True when a thin slab's XY size is a near-multiple of the TMO cell."""
    dx, dy, dz = bbox_size(box)
    if dz > 64.0:
        return False
    def near_multiple(value: float) -> bool:
        if value < cell_size - tol:
            return False
        nearest = round(value / cell_size) * cell_size
        return abs(value - nearest) <= tol
    return near_multiple(dx) and near_multiple(dy)


@dataclass
class ClassifiedSolid:
    ref: SolidRef
    role: str
    reason: str


@dataclass
class ClassifiedEntity:
    ref: EntityRef
    role: str
    reason: str


@dataclass
class Classification:
    solids: list[ClassifiedSolid] = field(default_factory=list)
    entities: list[ClassifiedEntity] = field(default_factory=list)
    unclassified_boundary: list[dict] = field(default_factory=list)

    def solids_with_role(self, role: str) -> list[ClassifiedSolid]:
        return [item for item in self.solids if item.role == role]

    def entities_with_role(self, role: str) -> list[ClassifiedEntity]:
        return [item for item in self.entities if item.role == role]


def classify_solid(solid: SolidRef) -> tuple[str, str]:
    if solid.bbox is None:
        return "unclassified", "solid has no measurable bounds"
    sky = has_sky(solid.materials)
    nodraw = has_nodraw(solid.materials)
    axis = thin_axis(solid.bbox)
    slab = is_cell_slab(solid.bbox)

    if sky and slab:
        return "shell_ceiling", "skybox slab covering a cell"
    if sky and axis in ("x", "y"):
        return "shell_wall", f"thin skybox wall on {axis}"
    if sky and axis == "z":
        return "shell_ceiling", "thin skybox ceiling"
    if sky:
        return "shell_extra", "skybox solid that is not a standard wall or ceiling"
    if nodraw and is_grid_slab(solid.bbox) and solid.owner == "world":
        return "shell_floor", "nodraw cell floor slab"
    if solid.owner == "world" and (
        is_temp_visgroup(solid.visgroups) or any("dev_measure" in mat for mat in solid.materials)
    ):
        return "temp_candidate", "world solid in a temporary visgroup or using a measure texture"
    return "content", "module content brush"


def classify_entity(entity: EntityRef) -> tuple[str, str]:
    model = entity.model.lower()
    if entity.classname in MOVER_CLASSNAMES:
        return "mover", f"intentional moving or path entity {entity.classname}"
    if entity.classname in ENV_CLASSNAMES or entity.classname.startswith("env_"):
        return "env", f"environment entity {entity.classname}"
    if STUB_MODEL_TOKEN in model:
        if is_end_visgroup(entity.visgroups):
            return "stub_candidate", "s0064 stub in an end visgroup"
        return "stub_candidate", "s0064 stub model"
    if DT_MODEL_TOKEN in model:
        return "dtconn_candidate", "double-track split switch model"
    if TRACK_MODEL_TOKEN in model:
        return "track", "trakpak3 track piece"
    return "content", "module content entity"


def classify_inventory(inv: Inventory) -> Classification:
    result = Classification()
    for solid in inv.solids:
        role, reason = classify_solid(solid)
        result.solids.append(ClassifiedSolid(solid, role, reason))
    mover_names = {
        entity.targetname
        for entity in inv.entities
        if entity.classname in MOVER_CLASSNAMES and entity.targetname
    }
    for entity in inv.entities:
        role, reason = classify_entity(entity)
        parent = entity.node.get("parentname")
        if role == "content" and parent and parent in mover_names:
            role, reason = "mover", f"prop parented to moving entity {parent}"
        result.entities.append(ClassifiedEntity(entity, role, reason))
    return result
