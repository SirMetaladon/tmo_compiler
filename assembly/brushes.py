"""Axis-aligned skybox brushes used to seal assembled joints.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

from onboarding.placement import IDAllocator, fmt_num
from onboarding.vmf_ast import VMFNode

from .constants import SKY_MATERIAL


def _side(
    side_id: str,
    plane: str,
    material: str,
    uaxis: str,
    vaxis: str,
) -> VMFNode:
    return VMFNode(
        name="side",
        kvs=[
            ("id", side_id),
            ("plane", plane),
            ("material", material),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ],
    )


def make_box(
    id_alloc: IDAllocator,
    mins: tuple[float, float, float],
    maxs: tuple[float, float, float],
    *,
    material: str = SKY_MATERIAL,
    visgroup_id: str | None = None,
) -> VMFNode:
    x0, y0, z0 = mins
    x1, y1, z1 = maxs
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    # Keep a minimum thickness so Hammer accepts the brush.
    if abs(x1 - x0) < 1.0:
        x1 = x0 + 1.0
    if abs(y1 - y0) < 1.0:
        y1 = y0 + 1.0
    if abs(z1 - z0) < 1.0:
        z1 = z0 + 1.0

    def p(x, y, z) -> str:
        return f"({fmt_num(x)} {fmt_num(y)} {fmt_num(z)})"

    planes = [
        (f"{p(x0, y1, z1)} {p(x1, y1, z1)} {p(x1, y0, z1)}", "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        (f"{p(x0, y0, z0)} {p(x1, y0, z0)} {p(x1, y1, z0)}", "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        (f"{p(x0, y1, z1)} {p(x0, y0, z1)} {p(x0, y0, z0)}", "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        (f"{p(x1, y1, z0)} {p(x1, y0, z0)} {p(x1, y0, z1)}", "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        (f"{p(x1, y1, z1)} {p(x0, y1, z1)} {p(x0, y1, z0)}", "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        (f"{p(x0, y0, z1)} {p(x1, y0, z1)} {p(x1, y0, z0)}", "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
    ]
    solid = VMFNode(name="solid", kvs=[("id", id_alloc.alloc_object_id())])
    for plane, uaxis, vaxis in planes:
        solid.children.append(_side(id_alloc.alloc_side_id(), plane, material, uaxis, vaxis))
    editor_kvs = [("visgroupshown", "1"), ("visgroupautoshown", "1")]
    if visgroup_id:
        editor_kvs.append(("visgroupid", visgroup_id))
    solid.children.append(VMFNode(name="editor", kvs=editor_kvs))
    return solid
