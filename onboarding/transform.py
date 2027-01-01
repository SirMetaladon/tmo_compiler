"""In-place translation of a parsed VMF, preserving object IDs.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

from .placement import (
    PLANE_RE,
    UV_AXIS_RE,
    Transform,
    _transform_dispinfo,
    fmt_num,
)
from .vmf_ast import VMFNode


def _translate_plane(plane_str: str, tf: Transform) -> str:
    pts = []
    for match in PLANE_RE.finditer(plane_str):
        x, y, z = float(match.group(1)), float(match.group(2)), float(match.group(3))
        nx, ny, nz = tf.apply_point(x, y, z)
        pts.append(f"({fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)})")
    if len(pts) != 3:
        return plane_str
    return " ".join(pts)


def _translate_uv_axis(axis_str: str, tf: Transform) -> str:
    match = UV_AXIS_RE.match(axis_str)
    if not match:
        return axis_str
    ux, uy, uz = float(match.group(1)), float(match.group(2)), float(match.group(3))
    shift = float(match.group(4))
    scale = float(match.group(5))
    tx, ty, tz = tf.translation
    if abs(scale) > 1e-12:
        new_shift = shift - (ux * tx + uy * ty + uz * tz) / scale
    else:
        new_shift = shift
    return (
        f"[{match.group(1)} {match.group(2)} {match.group(3)} {fmt_num(new_shift)}] "
        f"{match.group(5)}"
    )


def translate_solid_inplace(solid: VMFNode, tf: Transform) -> None:
    for child in solid.children:
        if child.name.lower() != "side":
            continue
        plane = child.get("plane")
        if plane:
            child.set("plane", _translate_plane(plane, tf))
        uaxis = child.get("uaxis")
        if uaxis:
            child.set("uaxis", _translate_uv_axis(uaxis, tf))
        vaxis = child.get("vaxis")
        if vaxis:
            child.set("vaxis", _translate_uv_axis(vaxis, tf))
        for vertices in child.find_children("vertices_plus"):
            new_kvs: list[tuple[str, str]] = []
            for key, value in vertices.kvs:
                if key.lower() == "v":
                    parts = value.split()
                    if len(parts) == 3:
                        nx, ny, nz = tf.apply_point(float(parts[0]), float(parts[1]), float(parts[2]))
                        value = f"{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}"
                new_kvs.append((key, value))
            vertices.kvs = new_kvs
        disp = child.find_child("dispinfo")
        if disp:
            _transform_dispinfo(disp, tf)


def _translate_origin_key(node: VMFNode, key: str, tf: Transform) -> None:
    value = node.get(key)
    if not value:
        return
    parts = value.split()
    if len(parts) != 3:
        return
    nx, ny, nz = tf.apply_point(float(parts[0]), float(parts[1]), float(parts[2]))
    node.set(key, f"{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}")


def translate_entity_inplace(entity: VMFNode, tf: Transform) -> None:
    classname = (entity.get("classname") or "").lower()
    _translate_origin_key(entity, "origin", tf)
    if classname in ("tp3_signal_master",):
        _translate_origin_key(entity, "cs_pos", tf)
    if classname in ("tp3_sign_prop",):
        _translate_origin_key(entity, "text_pos", tf)
    if classname in ("info_overlay", "info_overlay_accessor"):
        _translate_origin_key(entity, "basisorigin", tf)
    axis = entity.get("axis")
    if axis and "," in axis:
        p1s, p2s = axis.split(",", 1)
        p1 = p1s.split()
        p2 = p2s.split()
        if len(p1) == 3 and len(p2) == 3:
            a1 = tf.apply_point(float(p1[0]), float(p1[1]), float(p1[2]))
            a2 = tf.apply_point(float(p2[0]), float(p2[1]), float(p2[2]))
            entity.set(
                "axis",
                f"{fmt_num(a1[0])} {fmt_num(a1[1])} {fmt_num(a1[2])}, "
                f"{fmt_num(a2[0])} {fmt_num(a2[1])} {fmt_num(a2[2])}",
            )
    for child in entity.children:
        if child.name.lower() == "solid":
            translate_solid_inplace(child, tf)
        elif child.name.lower() == "hidden":
            for hidden_child in child.children:
                if hidden_child.name.lower() == "solid":
                    translate_solid_inplace(hidden_child, tf)


def translate_nodes_inplace(nodes: list[VMFNode], dx: float, dy: float, dz: float = 0.0) -> None:
    if abs(dx) < 1e-9 and abs(dy) < 1e-9 and abs(dz) < 1e-9:
        return
    tf = Transform(rot_z_deg=0, translation=(dx, dy, dz))
    for node in nodes:
        name = node.name.lower()
        if name == "world":
            for child in node.children:
                if child.name.lower() == "solid":
                    translate_solid_inplace(child, tf)
                elif child.name.lower() == "hidden":
                    for hidden_child in child.children:
                        if hidden_child.name.lower() == "solid":
                            translate_solid_inplace(hidden_child, tf)
        elif name == "entity":
            translate_entity_inplace(node, tf)
        elif name == "hidden":
            for child in node.children:
                if child.name.lower() == "entity":
                    translate_entity_inplace(child, tf)
                elif child.name.lower() == "solid":
                    translate_solid_inplace(child, tf)
        elif name == "cameras":
            for child in node.children:
                if child.name.lower() == "camera":
                    for key in ("position", "look"):
                        value = child.get(key)
                        if not value:
                            continue
                        parts = value.split()
                        if len(parts) == 3:
                            nx, ny, nz = tf.apply_point(float(parts[0]), float(parts[1]), float(parts[2]))
                            child.set(key, f"{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}")
        elif name == "cordons":
            for cordon in node.children:
                if cordon.name.lower() != "cordon":
                    continue
                for key in ("mins", "maxs"):
                    value = cordon.get(key)
                    if not value:
                        continue
                    raw = value.strip("() ")
                    parts = raw.split()
                    if len(parts) == 3:
                        nx, ny, nz = tf.apply_point(float(parts[0]), float(parts[1]), float(parts[2]))
                        cordon.set(key, f"({fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)})")
