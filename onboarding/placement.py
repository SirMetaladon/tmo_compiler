"""Standalone VMF transform, ID remapping, and entity-prefixing library.

TMO Project. Author: Metaladon.

Places collections of brushes, displacements, props, and entities with rigid
orthogonal Z rotations (0, 90, 180, 270 deg) and translations. Onboarding
uses the translation path and the name-prefix helpers.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .vmf_ast import VMFNode

PLANE_RE = re.compile(r"\(([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)")
UV_AXIS_RE = re.compile(
    r"^\s*\[\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\]\s+([-\d.eE+]+)\s*$"
)
BRACKET_VEC_RE = re.compile(
    r"^\s*\[\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\]\s*$"
)

# Standard Source + TrakPak3 entity keyvalues that reference another entity's targetname.
KNOWN_NAME_REF_KEYS = frozenset({
    "target",
    "parentname",
    "lightingorigin",
    "nextkey",
    "nextspot",
    "sourceentityname",
    "master",
    "filtername",
    "landmark",
    "attach1",
    "attach2",
    "targetentityname",
    "template01",
    "template02",
    "template03",
    "template04",
    # TrakPak3 entity links
    "lever",
    "linked_stand",
    "xing",
    "physmodel",
    "switch",
    "track",
    "stand",
    "next_track",
    "signal",
    "next_signal",
})

# Special Source I/O targets that must never be prefixed.
SPECIAL_IO_TARGETS = frozenset({
    "!activator",
    "!caller",
    "!self",
    "!player",
    "!pvsplayer",
    "!picker",
    "worldspawn",
})

# Keys whose values should never be treated as entity name references even if coincidentally equal.
NEVER_NAME_REF_KEYS = frozenset({
    "id",
    "classname",
    "model",
    "material",
    "origin",
    "angles",
    "movedir",
    "axis",
    "skin",
    "solid",
    "spawnflags",
    "rendercolor",
    "renderamt",
    "rendermode",
    "renderfx",
    "fademindist",
    "fademaxdist",
    "fadescale",
    "targetname",
})


def fmt_num(val: float) -> str:
    """Format a coordinate cleanly: integer if within 1e-6, else trimmed float."""
    if abs(val) < 1e-9:
        return "0"
    rounded = round(val)
    if abs(val - rounded) < 1e-6:
        return str(int(rounded))
    return f"{val:.6f}".rstrip("0").rstrip(".")


@dataclass(frozen=True)
class Transform:
    """Rigid orthogonal rotation around world Z (0/90/180/270 deg) + translation."""

    rot_z_deg: int = 0
    translation: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self) -> None:
        if self.rot_z_deg % 90 != 0:
            raise ValueError(f"rot_z_deg must be a multiple of 90, got {self.rot_z_deg}")

    @property
    def norm_rot(self) -> int:
        return self.rot_z_deg % 360

    def rotate_vec(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        r = self.norm_rot
        if r == 0:
            return (x, y, z)
        if r == 90:
            return (-y, x, z)
        if r == 180:
            return (-x, -y, z)
        if r == 270:
            return (y, -x, z)
        rad = math.radians(r)
        c, s = math.cos(rad), math.sin(rad)
        return (x * c - y * s, x * s + y * c, z)

    def apply_point(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        rx, ry, rz = self.rotate_vec(x, y, z)
        tx, ty, tz = self.translation
        return (rx + tx, ry + ty, rz + tz)

    def rotate_angles(self, pitch: float, yaw: float, roll: float) -> tuple[float, float, float]:
        """Exact Z-axis rotation of Source intrinsic Z-Y-X (pitch, yaw, roll) angles."""
        new_yaw = (yaw + self.norm_rot) % 360.0
        if abs(new_yaw - 360.0) < 1e-6 or abs(new_yaw) < 1e-6:
            new_yaw = 0.0
        return (pitch, new_yaw, roll)


@dataclass
class IDAllocator:
    """Monotonic global ID allocator for VMF solids, sides, entities, groups, and visgroups."""

    next_object_id: int = 2  # 1 is reserved for worldspawn
    next_side_id: int = 1
    next_group_id: int = 1
    next_visgroup_id: int = 1

    def alloc_object_id(self) -> str:
        val = self.next_object_id
        self.next_object_id += 1
        return str(val)

    def alloc_side_id(self) -> str:
        val = self.next_side_id
        self.next_side_id += 1
        return str(val)

    def alloc_group_id(self) -> str:
        val = self.next_group_id
        self.next_group_id += 1
        return str(val)

    def alloc_visgroup_id(self) -> str:
        val = self.next_visgroup_id
        self.next_visgroup_id += 1
        return str(val)


@dataclass
class PlacementStats:
    solids: int = 0
    hidden_solids: int = 0
    sides: int = 0
    displacements: int = 0
    entities: int = 0
    hidden_entities: int = 0
    groups: int = 0
    renamed_targetnames: int = 0
    updated_name_refs: int = 0
    updated_io_targets: int = 0
    remapped_overlay_sides: int = 0


def _transform_plane(plane_str: str, tf: Transform) -> str:
    pts = []
    for m in PLANE_RE.finditer(plane_str):
        x, y, z = float(m.group(1)), float(m.group(2)), float(m.group(3))
        nx, ny, nz = tf.apply_point(x, y, z)
        pts.append(f"({fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)})")
    if len(pts) != 3:
        return plane_str
    return " ".join(pts)


def _transform_uv_axis(axis_str: str, tf: Transform) -> str:
    """Transform uaxis/vaxis [ux uy uz shift] scale with exact shift compensation.

    Since u(P) = (U . P)/scale + shift and P' = R P + T, U' = R U:
    u'(P') = (U' . (R P + T))/scale + shift' = (U . P)/scale + (U' . T)/scale + shift'
    Setting u'(P') = u(P) gives shift' = shift - (U' . T)/scale.
    """
    m = UV_AXIS_RE.match(axis_str)
    if not m:
        return axis_str
    ux, uy, uz = float(m.group(1)), float(m.group(2)), float(m.group(3))
    shift = float(m.group(4))
    scale = float(m.group(5))
    nux, nuy, nuz = tf.rotate_vec(ux, uy, uz)
    tx, ty, tz = tf.translation
    if abs(scale) > 1e-12:
        new_shift = shift - (nux * tx + nuy * ty + nuz * tz) / scale
    else:
        new_shift = shift

    # Preserve the author's texture precision; cardinal rotations only swap
    # components and change signs.
    ox, oy, oz = m.group(1), m.group(2), m.group(3)

    def neg(text: str) -> str:
        if float(text) == 0:
            return text
        if text.startswith("-"):
            return text[1:]
        return "-" + text

    rx, ry = {
        0: (ox, oy),
        90: (neg(oy), ox),
        180: (neg(ox), neg(oy)),
        270: (oy, neg(ox)),
    }[tf.norm_rot]
    def keep(text: str, value: float) -> str:
        # Keep the previous normalized formatting whenever it loses no precision.
        formatted = fmt_num(value)
        return formatted if float(formatted) == value else text

    rx = keep(rx, nux)
    ry = keep(ry, nuy)
    rz = keep(oz, nuz)
    return f"[{rx} {ry} {rz} {fmt_num(new_shift)}] {keep(m.group(5), scale)}"


def _transform_dispinfo(disp: VMFNode, tf: Transform) -> None:
    """Transform displacement startposition and vector grids in place."""
    sp = disp.get("startposition")
    if sp:
        m = BRACKET_VEC_RE.match(sp)
        if m:
            nx, ny, nz = tf.apply_point(float(m.group(1)), float(m.group(2)), float(m.group(3)))
            disp.set("startposition", f"[{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}]")

    if tf.norm_rot == 0:
        return

    for sub_name in ("normals", "offsets", "offset_normals"):
        sub = disp.find_child(sub_name)
        if not sub:
            continue
        new_kvs: list[tuple[str, str]] = []
        for k, v in sub.kvs:
            nums = v.split()
            if len(nums) % 3 == 0:
                out_nums: list[str] = []
                for i in range(0, len(nums), 3):
                    vx, vy, vz = float(nums[i]), float(nums[i + 1]), float(nums[i + 2])
                    rx, ry, rz = tf.rotate_vec(vx, vy, vz)
                    out_nums.extend((fmt_num(rx), fmt_num(ry), fmt_num(rz)))
                new_kvs.append((k, " ".join(out_nums)))
            else:
                new_kvs.append((k, v))
        sub.kvs = new_kvs


def _remap_editor(
    node: VMFNode,
    group_map: dict[str, str],
    visgroup_map: dict[str, str],
    module_visgroup_id: str | None,
) -> None:
    editor = node.find_child("editor")
    if not editor:
        if module_visgroup_id:
            editor = VMFNode(name="editor", kvs=[("visgroupid", module_visgroup_id)])
            node.children.append(editor)
        return

    new_kvs: list[tuple[str, str]] = []
    has_vg = False
    for k, v in editor.kvs:
        kl = k.lower()
        if kl == "groupid":
            new_kvs.append((k, group_map.get(v, v)))
        elif kl == "visgroupid":
            mapped = visgroup_map.get(v)
            if mapped:
                new_kvs.append((k, mapped))
                has_vg = True
        else:
            new_kvs.append((k, v))
    if module_visgroup_id and not has_vg:
        new_kvs.append(("visgroupid", module_visgroup_id))
    editor.kvs = new_kvs


def transform_solid(
    solid: VMFNode,
    tf: Transform,
    id_alloc: IDAllocator,
    side_id_map: dict[str, str],
    group_map: dict[str, str],
    visgroup_map: dict[str, str],
    module_visgroup_id: str | None = None,
    stats: PlacementStats | None = None,
) -> VMFNode:
    """Clone, transform, and remap IDs on a single VMF solid block."""
    out = solid.clone()
    out.set("id", id_alloc.alloc_object_id())

    for child in out.children:
        if child.name.lower() == "side":
            old_sid = child.get("id")
            new_sid = id_alloc.alloc_side_id()
            if old_sid is not None:
                side_id_map[old_sid] = new_sid
            child.set("id", new_sid)
            if stats:
                stats.sides += 1

            plane = child.get("plane")
            if plane:
                child.set("plane", _transform_plane(plane, tf))

            uaxis = child.get("uaxis")
            if uaxis:
                child.set("uaxis", _transform_uv_axis(uaxis, tf))

            vaxis = child.get("vaxis")
            if vaxis:
                child.set("vaxis", _transform_uv_axis(vaxis, tf))

            # Hammer++ stores each face's world-space vertices here.
            for vertices in child.find_children("vertices_plus"):
                transformed = []
                for vk, vv in vertices.kvs:
                    vec = _parse_vec3(vv) if vk.lower() == "v" else None
                    if vec:
                        vx, vy, vz = tf.apply_point(*vec)
                        vv = f"{fmt_num(vx)} {fmt_num(vy)} {fmt_num(vz)}"
                    transformed.append((vk, vv))
                vertices.kvs = transformed

            disp = child.find_child("dispinfo")
            if disp:
                _transform_dispinfo(disp, tf)
                if stats:
                    stats.displacements += 1

    _remap_editor(out, group_map, visgroup_map, module_visgroup_id)
    return out


def _prefix_name(name: str, prefix: str) -> str:
    if not name or not prefix:
        return name
    if name.lower() in SPECIAL_IO_TARGETS:
        return name
    return f"{prefix}{name}"


def _parse_vec3(s: str) -> tuple[float, float, float] | None:
    parts = s.split()
    if len(parts) != 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def transform_entity(
    entity: VMFNode,
    tf: Transform,
    id_alloc: IDAllocator,
    side_id_map: dict[str, str],
    group_map: dict[str, str],
    visgroup_map: dict[str, str],
    module_visgroup_id: str | None = None,
    name_prefix: str = "",
    module_targetnames: frozenset[str] = frozenset(),
    stats: PlacementStats | None = None,
) -> VMFNode:
    """Clone, transform, remap IDs, and prefix names/references on a VMF entity."""
    out = entity.clone()
    out.set("id", id_alloc.alloc_object_id())
    classname = (out.get("classname") or "").lower()

    new_kvs: list[tuple[str, str]] = []
    for k, v in out.kvs:
        kl = k.lower()
        if kl == "origin" or (classname, kl) in (
            ("tp3_signal_master", "cs_pos"),
            ("tp3_sign_prop", "text_pos"),
            ("info_overlay_accessor", "basisorigin"),
        ):
            vec = _parse_vec3(v)
            if vec:
                nx, ny, nz = tf.apply_point(*vec)
                v = f"{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}"
        elif kl in ("angles", "movedir"):
            vec = _parse_vec3(v)
            if vec:
                p, y, r = tf.rotate_angles(*vec)
                v = f"{fmt_num(p)} {fmt_num(y)} {fmt_num(r)}"
        elif kl == "axis" and "," in v:
            p1s, p2s = v.split(",", 1)
            v1, v2 = _parse_vec3(p1s.strip()), _parse_vec3(p2s.strip())
            if v1 and v2:
                a1 = tf.apply_point(*v1)
                a2 = tf.apply_point(*v2)
                v = f"{fmt_num(a1[0])} {fmt_num(a1[1])} {fmt_num(a1[2])}, {fmt_num(a2[0])} {fmt_num(a2[1])} {fmt_num(a2[2])}"
        elif classname == "info_overlay_accessor" and kl in ("basisu", "basisv", "basisnormal"):
            vec = _parse_vec3(v)
            if vec:
                v = " ".join(fmt_num(c) for c in tf.rotate_vec(*vec))
        elif (classname, kl) in (
            ("env_fog_controller", "fogdir"),
            ("env_skypaint", "sunnormal"),
        ):
            vec = _parse_vec3(v)
            if vec:
                v = " ".join(fmt_num(c) for c in tf.rotate_vec(*vec))
        elif classname == "func_physbox" and kl == "gibdir":
            vec = _parse_vec3(v)
            if vec:
                v = " ".join(fmt_num(c) for c in tf.rotate_angles(*vec))
        elif kl == "angle":
            # Legacy single-value yaw. -1 and -2 mean straight up and straight down.
            try:
                legacy_yaw = float(v)
            except ValueError:
                legacy_yaw = None
            if legacy_yaw is not None and legacy_yaw not in (-1.0, -2.0) and tf.norm_rot:
                v = fmt_num(tf.rotate_angles(0.0, legacy_yaw, 0.0)[1])
        elif classname == "info_overlay" and kl == "basisorigin":
            vec = _parse_vec3(v)
            if vec:
                nx, ny, nz = tf.apply_point(*vec)
                v = f"{fmt_num(nx)} {fmt_num(ny)} {fmt_num(nz)}"
        elif classname == "info_overlay" and kl in ("basisu", "basisv", "basisnormal"):
            vec = _parse_vec3(v)
            if vec:
                rx, ry, rz = tf.rotate_vec(*vec)
                v = f"{fmt_num(rx)} {fmt_num(ry)} {fmt_num(rz)}"
        elif classname == "info_overlay" and kl == "sides":
            mapped_sides = [side_id_map.get(s, s) for s in v.split()]
            v = " ".join(mapped_sides)
            if stats:
                stats.remapped_overlay_sides += len(mapped_sides)
        elif kl == "targetname" and v and name_prefix:
            v = _prefix_name(v, name_prefix)
            if stats:
                stats.renamed_targetnames += 1
        elif name_prefix and v and kl not in NEVER_NAME_REF_KEYS:
            if kl in KNOWN_NAME_REF_KEYS or v in module_targetnames:
                if v.lower() not in SPECIAL_IO_TARGETS:
                    # Preserve wildcard suffix if present
                    v = _prefix_name(v, name_prefix)
                    if stats:
                        stats.updated_name_refs += 1
        new_kvs.append((k, v))
    out.kvs = new_kvs

    # Transform child solids, hidden solids, and I/O connections
    new_children: list[VMFNode] = []
    for child in out.children:
        cl = child.name.lower()
        if cl == "solid":
            new_children.append(
                transform_solid(child, tf, id_alloc, side_id_map, group_map, visgroup_map, module_visgroup_id, stats)
            )
            if stats:
                stats.solids += 1
        elif cl == "hidden":
            h_clone = VMFNode(name=child.name, kvs=list(child.kvs))
            for hc in child.children:
                if hc.name.lower() == "solid":
                    h_clone.children.append(
                        transform_solid(hc, tf, id_alloc, side_id_map, group_map, visgroup_map, module_visgroup_id, stats)
                    )
                    if stats:
                        stats.hidden_solids += 1
                else:
                    h_clone.children.append(hc.clone())
            new_children.append(h_clone)
        elif cl == "connections" and name_prefix:
            c_clone = VMFNode(name=child.name)
            for ck, cv in child.kvs:
                # Source I/O format: "target,input,param,delay,refire" (or \x1b separator)
                sep = "\x1b" if "\x1b" in cv else ","
                parts = cv.split(sep)
                if parts and parts[0] and parts[0].lower() not in SPECIAL_IO_TARGETS:
                    parts[0] = _prefix_name(parts[0], name_prefix)
                    if stats:
                        stats.updated_io_targets += 1
                c_clone.kvs.append((ck, sep.join(parts)))
            new_children.append(c_clone)
        else:
            new_children.append(child)
    out.children = new_children

    _remap_editor(out, group_map, visgroup_map, module_visgroup_id)
    return out


def collect_targetnames(nodes: list[VMFNode]) -> frozenset[str]:
    """Collect all entity targetnames in a parsed VMF (visible and hidden)."""
    names: set[str] = set()
    for node in nodes:
        nl = node.name.lower()
        if nl == "entity":
            tn = node.get("targetname")
            if tn:
                names.add(tn)
        elif nl == "hidden":
            for hc in node.children:
                if hc.name.lower() == "entity":
                    tn = hc.get("targetname")
                    if tn:
                        names.add(tn)
    return frozenset(names)


def remap_visgroups_under_parent(
    nodes: list[VMFNode],
    parent_name: str,
    id_alloc: IDAllocator,
    color: str = "180 200 220",
) -> tuple[VMFNode, dict[str, str], str]:
    """Create a parent visgroup for a module and remap all its child visgroups beneath it."""
    parent_id = id_alloc.alloc_visgroup_id()
    parent_vg = VMFNode(
        name="visgroup",
        kvs=[("name", parent_name), ("visgroupid", parent_id), ("color", color)],
    )
    vg_map: dict[str, str] = {}

    def clone_vg(src: VMFNode) -> VMFNode:
        old_id = src.get("visgroupid")
        new_id = id_alloc.alloc_visgroup_id()
        if old_id is not None:
            vg_map[old_id] = new_id
        dst = VMFNode(name="visgroup", kvs=[])
        for k, v in src.kvs:
            if k.lower() == "visgroupid":
                dst.kvs.append((k, new_id))
            else:
                dst.kvs.append((k, v))
        for ch in src.children:
            if ch.name.lower() == "visgroup":
                dst.children.append(clone_vg(ch))
        return dst

    for node in nodes:
        if node.name.lower() == "visgroups":
            for ch in node.children:
                if ch.name.lower() == "visgroup":
                    parent_vg.children.append(clone_vg(ch))

    return parent_vg, vg_map, parent_id
