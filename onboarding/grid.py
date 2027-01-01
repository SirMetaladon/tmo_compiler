"""Derive the TMO 4080-unit module frame from classified shell geometry.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .classify import Classification, has_sky, is_grid_slab
from .constants import CELL_SIZE, HALF_CELL, PLANE_TOL
from .inventory import BBox, bbox_size, union_bbox


@dataclass
class Cell:
    ix: int
    iy: int
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @property
    def center(self) -> tuple[float, float]:
        return ((self.min_x + self.max_x) / 2.0, (self.min_y + self.max_y) / 2.0)


@dataclass
class ModuleFrame:
    shell_bbox: BBox | None
    floor_bbox: BBox | None
    ceiling_bbox: BBox | None
    frame_bbox: BBox | None
    snapped_min: tuple[float, float] | None
    snapped_max: tuple[float, float] | None
    cells: list[Cell] = field(default_factory=list)
    nx: int = 0
    ny: int = 0
    shell_size: tuple[float, float, float] | None = None
    frame_size: tuple[float, float] | None = None
    shell_multiple_error: tuple[float, float] | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def occupied(self) -> list[tuple[int, int]]:
        return [(c.ix, c.iy) for c in self.cells]


def _almost_multiple(value: float, step: float, tol: float = 8.0) -> bool:
    if step <= 0:
        return False
    nearest = round(value / step) * step
    return abs(value - nearest) <= tol


def _snap_span(min_v: float, max_v: float) -> tuple[float, float, float]:
    """Return (snapped_min, snapped_max, size_error) for one axis."""
    size = max_v - min_v
    cells = max(1, int(round(size / CELL_SIZE)))
    snapped_size = cells * CELL_SIZE
    # Prefer the edge that already sits on a 4080 lattice of cell slabs.
    # Fall back to keeping the minimum and trimming the far side.
    snapped_min = min_v
    snapped_max = min_v + snapped_size
    return snapped_min, snapped_max, size - snapped_size


def _slab_cells(boxes: list[BBox]) -> list[BBox]:
    cells: list[BBox] = []
    for box in boxes:
        dx, dy, _ = bbox_size(box)
        if abs(dx - CELL_SIZE) <= 32.0 and abs(dy - CELL_SIZE) <= 32.0:
            cells.append(box)
        elif dx >= CELL_SIZE - 32.0 and dy >= CELL_SIZE - 32.0:
            # Multi-cell slab: split on the 4080 lattice implied by its min corner.
            nx = max(1, int(round(dx / CELL_SIZE)))
            ny = max(1, int(round(dy / CELL_SIZE)))
            for ix in range(nx):
                for iy in range(ny):
                    cells.append((
                        box[0] + ix * CELL_SIZE,
                        box[1] + iy * CELL_SIZE,
                        box[2],
                        box[0] + (ix + 1) * CELL_SIZE,
                        box[1] + (iy + 1) * CELL_SIZE,
                        box[5],
                    ))
    return cells


def derive_frame(classification: Classification, sealed_shell: bool = False) -> ModuleFrame:
    sky_boxes = [
        item.ref.bbox
        for item in classification.solids
        if item.ref.bbox and has_sky(item.ref.materials)
    ]
    floor_boxes = [
        item.ref.bbox
        for item in classification.solids_with_role("shell_floor")
        if item.ref.bbox and is_grid_slab(item.ref.bbox)
    ]
    ceiling_boxes = [
        item.ref.bbox
        for item in classification.solids
        if item.role == "shell_ceiling" and item.ref.bbox and is_grid_slab(item.ref.bbox)
    ]
    wall_boxes = [
        item.ref.bbox
        for item in classification.solids_with_role("shell_wall")
        if item.ref.bbox
    ]

    shell_bbox = union_bbox(sky_boxes)
    floor_bbox = union_bbox(floor_boxes)
    ceiling_bbox = union_bbox(ceiling_boxes)
    frame = ModuleFrame(
        shell_bbox=shell_bbox,
        floor_bbox=floor_bbox,
        ceiling_bbox=ceiling_bbox,
        frame_bbox=None,
        snapped_min=None,
        snapped_max=None,
    )

    if shell_bbox:
        sx, sy, sz = bbox_size(shell_bbox)
        frame.shell_size = (sx, sy, sz)
        frame.shell_multiple_error = (
            sx - round(sx / CELL_SIZE) * CELL_SIZE,
            sy - round(sy / CELL_SIZE) * CELL_SIZE,
        )

    # Cell slabs (floors and ceilings near 4080 x 4080) are the most reliable
    # frame source. Skybox walls confirm the outer seal.
    slab_boxes = _slab_cells(floor_boxes + ceiling_boxes)
    source_boxes = slab_boxes or wall_boxes or sky_boxes
    source_bbox = union_bbox(source_boxes)
    if source_bbox is None:
        frame.notes.append("no skybox or floor slabs found; frame cannot be derived")
        return frame

    # If slabs exist, use their union. Otherwise snap the skybox bbox.
    if slab_boxes:
        frame_bbox = union_bbox(slab_boxes)
        assert frame_bbox is not None
        min_x, min_y = frame_bbox[0], frame_bbox[1]
        max_x, max_y = frame_bbox[3], frame_bbox[4]
        # Snap tiny authoring noise (PFH has a 0.000244 Y origin).
        if abs(min_x - round(min_x)) <= PLANE_TOL:
            min_x = float(round(min_x))
        if abs(min_y - round(min_y)) <= PLANE_TOL:
            min_y = float(round(min_y))
        if abs(max_x - round(max_x)) <= PLANE_TOL:
            max_x = float(round(max_x))
        if abs(max_y - round(max_y)) <= PLANE_TOL:
            max_y = float(round(max_y))
        nx = max(1, int(round((max_x - min_x) / CELL_SIZE)))
        ny = max(1, int(round((max_y - min_y) / CELL_SIZE)))
        max_x = min_x + nx * CELL_SIZE
        max_y = min_y + ny * CELL_SIZE
    else:
        min_x, min_y = source_bbox[0], source_bbox[1]
        max_x, max_y = source_bbox[3], source_bbox[4]
        min_x, max_x, err_x = _snap_span(min_x, max_x)
        min_y, max_y, err_y = _snap_span(min_y, max_y)
        nx = max(1, int(round((max_x - min_x) / CELL_SIZE)))
        ny = max(1, int(round((max_y - min_y) / CELL_SIZE)))
        if abs(err_x) > PLANE_TOL or abs(err_y) > PLANE_TOL:
            frame.notes.append(
                f"skybox span snapped to {nx}x{ny} cells; raw error ({err_x:.3f}, {err_y:.3f})"
            )

    z0 = source_bbox[2]
    z1 = source_bbox[5]
    if shell_bbox:
        z0 = min(z0, shell_bbox[2])
        z1 = max(z1, shell_bbox[5])
    frame.frame_bbox = (min_x, min_y, z0, max_x, max_y, z1)
    frame.snapped_min = (min_x, min_y)
    frame.snapped_max = (max_x, max_y)
    frame.nx = nx
    frame.ny = ny
    frame.frame_size = (max_x - min_x, max_y - min_y)

    occupied: set[tuple[int, int]] = set()
    if slab_boxes:
        for box in slab_boxes:
            cx = (box[0] + box[3]) / 2.0
            cy = (box[1] + box[4]) / 2.0
            ix = int(math.floor((cx - min_x) / CELL_SIZE))
            iy = int(math.floor((cy - min_y) / CELL_SIZE))
            if 0 <= ix < nx and 0 <= iy < ny:
                occupied.add((ix, iy))
    if not occupied:
        for ix in range(nx):
            for iy in range(ny):
                occupied.add((ix, iy))
        frame.notes.append("occupied cells inferred from the rectangular frame; no cell slabs found")

    for ix, iy in sorted(occupied):
        frame.cells.append(
            Cell(
                ix=ix,
                iy=iy,
                min_x=min_x + ix * CELL_SIZE,
                min_y=min_y + iy * CELL_SIZE,
                max_x=min_x + (ix + 1) * CELL_SIZE,
                max_y=min_y + (iy + 1) * CELL_SIZE,
            )
        )

    if shell_bbox and frame.frame_bbox:
        dx = (shell_bbox[3] - shell_bbox[0]) - (frame.frame_bbox[3] - frame.frame_bbox[0])
        dy = (shell_bbox[4] - shell_bbox[1]) - (frame.frame_bbox[4] - frame.frame_bbox[1])
        if abs(dx) > PLANE_TOL or abs(dy) > PLANE_TOL:
            frame.notes.append(
                f"skybox shell is {dx:.3f} x {dy:.3f} units larger than the snapped cell frame"
            )

    # After safe repairs, extras that stick outside the snapped frame are hidden.
    # QC then measures the sealed shell that remains on the 4080 lattice.
    if sealed_shell and frame.frame_bbox:
        sealed_boxes = []
        fx0, fy0, _, fx1, fy1, _ = frame.frame_bbox
        for box in sky_boxes:
            overflow = max(fx0 - box[0], fy0 - box[1], box[3] - fx1, box[4] - fy1, 0.0)
            if overflow <= 1.0:
                sealed_boxes.append(box)
        sealed = union_bbox(sealed_boxes)
        if sealed:
            frame.shell_bbox = sealed
            sx, sy, sz = bbox_size(sealed)
            frame.shell_size = (sx, sy, sz)
            frame.shell_multiple_error = (
                sx - round(sx / CELL_SIZE) * CELL_SIZE,
                sy - round(sy / CELL_SIZE) * CELL_SIZE,
            )
    return frame


def cell_edge_centers(frame: ModuleFrame) -> list[dict]:
    """Return candidate mainline ports: cell-edge centers on the footprint boundary."""
    occupied = {(c.ix, c.iy) for c in frame.cells}
    ports: list[dict] = []
    sides = (
        ("E", 1, 0, lambda c: (c.max_x, c.center[1])),
        ("W", -1, 0, lambda c: (c.min_x, c.center[1])),
        ("N", 0, 1, lambda c: (c.center[0], c.max_y)),
        ("S", 0, -1, lambda c: (c.center[0], c.min_y)),
    )
    for cell in frame.cells:
        for side, ox, oy, point_fn in sides:
            neighbor = (cell.ix + ox, cell.iy + oy)
            if neighbor in occupied:
                continue
            x, y = point_fn(cell)
            ports.append({
                "cell": (cell.ix, cell.iy),
                "side": side,
                "outward": (ox, oy),
                "x": x,
                "y": y,
            })
    return ports


def nearest_port(frame: ModuleFrame, x: float, y: float) -> dict | None:
    ports = cell_edge_centers(frame)
    if not ports:
        return None
    best = min(ports, key=lambda p: math.hypot(p["x"] - x, p["y"] - y))
    best = dict(best)
    best["distance"] = math.hypot(best["x"] - x, best["y"] - y)
    best["along_edge_offset"] = abs((best["y"] - y) if best["side"] in ("E", "W") else (best["x"] - x))
    best["plane_offset"] = abs((best["x"] - x) if best["side"] in ("E", "W") else (best["y"] - y))
    return best
