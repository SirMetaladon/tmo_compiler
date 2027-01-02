"""Grid, heading, and cell-rectangle helpers for assembly placement.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

from onboarding.placement import Transform

from .constants import CELL_SIZE, DEG_TO_HEADING, GRID_ORIGIN, HEADING_OUTWARD


def heading_deg(label: str) -> int:
    outward = HEADING_OUTWARD[label]
    return {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[outward]


def outward_heading(outward: tuple[int, int]) -> str:
    return {(1, 0): "E", (0, 1): "N", (-1, 0): "W", (0, -1): "S"}[outward]


def rotate_outward(outward: tuple[int, int], rot_z_deg: int) -> tuple[int, int]:
    tf = Transform(rot_z_deg=rot_z_deg)
    rx, ry, _ = tf.rotate_vec(float(outward[0]), float(outward[1]), 0.0)
    return (int(round(rx)), int(round(ry)))


def opposite(outward: tuple[int, int]) -> tuple[int, int]:
    return (-outward[0], -outward[1])


def cell_rect(ix: int, iy: int) -> tuple[float, float, float, float]:
    x0 = ix * CELL_SIZE
    y0 = iy * CELL_SIZE
    return (x0, y0, x0 + CELL_SIZE, y0 + CELL_SIZE)


def transform_rect(
    rect: tuple[float, float, float, float],
    tf: Transform,
) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = rect
    corners = [tf.apply_point(x, y, 0.0) for x in (x0, x1) for y in (y0, y1)]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    return (min(xs), min(ys), max(xs), max(ys))


def transform_bbox(
    bbox: tuple[float, float, float, float, float, float],
    tf: Transform,
) -> tuple[float, float, float, float, float, float]:
    x0, y0, z0, x1, y1, z1 = bbox
    corners = [
        tf.apply_point(x, y, z)
        for x in (x0, x1)
        for y in (y0, y1)
        for z in (z0, z1)
    ]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    zs = [c[2] for c in corners]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def grid_cell_rect(cx: int, cy: int) -> tuple[float, float, float, float]:
    x0 = GRID_ORIGIN + cx * CELL_SIZE
    y0 = GRID_ORIGIN + cy * CELL_SIZE
    return (x0, y0, x0 + CELL_SIZE, y0 + CELL_SIZE)


def rect_center(rect: tuple[float, float, float, float]) -> tuple[float, float]:
    return ((rect[0] + rect[2]) / 2.0, (rect[1] + rect[3]) / 2.0)


def rect_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    eps: float = 1.0,
) -> tuple[float, float] | None:
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    if ox > eps and oy > eps:
        return (ox, oy)
    return None


def z_separated(
    a: tuple[float, float],
    b: tuple[float, float],
    clearance: float,
) -> bool:
    """True when one interval is entirely above the other by at least clearance."""
    if a[0] >= b[1] + clearance:
        return True
    if b[0] >= a[1] + clearance:
        return True
    return False


def heading_after_rotation(local_heading: str, rot_z_deg: int) -> str:
    return outward_heading(rotate_outward(HEADING_OUTWARD[local_heading], rot_z_deg))


def rotation_to_face(local_heading: str, world_heading: str) -> int:
    return (heading_deg(world_heading) - heading_deg(local_heading)) % 360


def deg_heading(deg: int) -> str:
    return DEG_TO_HEADING[deg % 360]
