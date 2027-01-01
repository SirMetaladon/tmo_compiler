"""Mainline end-stub audit for TMO modules.

TMO Project onboarding. Author: Metaladon.

TrakPak3 s0064 stubs extend 64 units opposite the model forward vector, so
the joint midpoint is origin - 32 * forward(yaw).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .classify import Classification, is_end_visgroup
from .constants import (
    CENTER_TOL,
    DT_MODEL_TOKEN,
    DT_NEAR,
    EDGE_NEAR,
    STUB_GAP_TOL,
    STUB_MODEL_TOKEN,
    TRACK_IGNORE_TOKENS,
    TRACK_MODEL_TOKEN,
)
from .grid import ModuleFrame, nearest_port
from .inventory import cardinal_forward, cardinal_yaw

TP3_OFF_RE = re.compile(r"([+-]\d+)x([+-]?\d+)x([+-]?\d+)")


@dataclass
class EndpointAudit:
    label: str
    entity_id: str | None
    model: str
    origin: tuple[float, float, float]
    yaw: float
    midpoint: tuple[float, float, float]
    hidden: bool
    visgroups: list[str]
    source: str
    side: str | None
    cell: tuple[int, int] | None
    outward: tuple[int, int] | None
    heading: str | None
    along_edge_offset: float | None
    plane_offset: float | None
    centered: bool
    pointing_outward: bool
    internal_gap: float | None
    gap_ok: bool
    double_track: bool
    dt_model: str | None
    dt_origin: tuple[float, float, float] | None
    issues: list[str] = field(default_factory=list)


def stub_midpoint(origin: tuple[float, float, float], yaw: float) -> tuple[float, float, float]:
    forward = cardinal_forward(yaw)
    if forward is None:
        rad = math.radians(yaw)
        fx, fy = math.cos(rad), math.sin(rad)
    else:
        fx, fy = float(forward[0]), float(forward[1])
    return (origin[0] - 32.0 * fx, origin[1] - 32.0 * fy, origin[2])


def _heading_label(outward: tuple[int, int] | None) -> str | None:
    if outward is None:
        return None
    return {(1, 0): "E", (-1, 0): "W", (0, 1): "N", (0, -1): "S"}.get(outward)


def _is_running_track(model: str) -> bool:
    lowered = model.lower()
    if TRACK_MODEL_TOKEN not in lowered:
        return False
    return not any(token in lowered for token in TRACK_IGNORE_TOKENS)


def _rotate_yaw(dx: float, dy: float, yaw: float) -> tuple[float, float]:
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    return (dx * c - dy * s, dx * s + dy * c)


def _track_joints(origin: tuple[float, float, float], yaw: float, model: str) -> list[tuple[float, float, float]]:
    joints = [origin]
    for match in TP3_OFF_RE.finditer(model):
        dx, dy, dz = float(match.group(1)), float(match.group(2)), float(match.group(3))
        rx, ry = _rotate_yaw(dx, dy, yaw)
        joints.append((origin[0] + rx, origin[1] + ry, origin[2] + dz))
    return joints


def _track_points(classification: Classification) -> list[tuple[tuple[float, float, float], str, bool, float]]:
    points = []
    for item in classification.entities:
        model = item.ref.model
        if not _is_running_track(model):
            continue
        if item.ref.origin is None or item.ref.angles is None:
            continue
        points.append((item.ref.origin, model, item.ref.hidden, item.ref.angles[1]))
    return points


def _measure_gap(
    midpoint: tuple[float, float, float],
    outward: tuple[int, int],
    stub_origin: tuple[float, float, float],
    classification: Classification,
) -> float | None:
    inward_end = (
        midpoint[0] - 32.0 * outward[0],
        midpoint[1] - 32.0 * outward[1],
        midpoint[2],
    )
    best: float | None = None
    for origin, model, hidden, yaw in _track_points(classification):
        if hidden:
            continue
        if STUB_MODEL_TOKEN in model.lower() and math.dist(origin, stub_origin) < 1.0:
            continue
        for joint in _track_joints(origin, yaw, model):
            dist = math.dist(inward_end, joint)
            if dist <= 256.0 and (best is None or dist < best):
                best = dist
    return None if best is None else round(best, 3)


def _find_dt(
    midpoint: tuple[float, float, float],
    classification: Classification,
) -> tuple[bool, str | None, tuple[float, float, float] | None]:
    best = None
    for item in classification.entities:
        if DT_MODEL_TOKEN not in item.ref.model.lower():
            continue
        if item.ref.origin is None:
            continue
        dist = math.dist(item.ref.origin, midpoint)
        if dist <= DT_NEAR and (best is None or dist < best[0]):
            best = (dist, item.ref.model.split("/")[-1], item.ref.origin)
    if best is None:
        return False, None, None
    return True, best[1], best[2]


def _select_stub_candidates(classification: Classification, frame: ModuleFrame) -> list:
    tagged = []
    untagged = []
    for item in classification.entities:
        if STUB_MODEL_TOKEN not in item.ref.model.lower():
            continue
        if item.ref.origin is None or item.ref.angles is None:
            continue
        if is_end_visgroup(item.ref.visgroups):
            tagged.append(item)
        else:
            untagged.append(item)
    if tagged:
        return tagged

    # Fallback: s0064 pieces whose midpoint sits near a footprint edge.
    near = []
    if frame.frame_bbox is None:
        return untagged
    x0, y0, _, x1, y1, _ = frame.frame_bbox
    for item in untagged:
        mid = stub_midpoint(item.ref.origin, item.ref.angles[1])
        if (
            abs(mid[0] - x0) <= EDGE_NEAR
            or abs(mid[0] - x1) <= EDGE_NEAR
            or abs(mid[1] - y0) <= EDGE_NEAR
            or abs(mid[1] - y1) <= EDGE_NEAR
        ):
            near.append(item)
    return near


def audit_endpoints(classification: Classification, frame: ModuleFrame) -> list[EndpointAudit]:
    candidates = _select_stub_candidates(classification, frame)
    audits: list[EndpointAudit] = []
    for item in candidates:
        origin = item.ref.origin
        yaw = item.ref.angles[1]
        assert origin is not None
        mid = stub_midpoint(origin, yaw)
        issues: list[str] = []
        source = "visgroup" if is_end_visgroup(item.ref.visgroups) else "boundary_s0064"
        port = nearest_port(frame, mid[0], mid[1]) if frame.frame_bbox else None
        side = port["side"] if port else None
        cell = port["cell"] if port else None
        outward = port["outward"] if port else None
        along = port["along_edge_offset"] if port else None
        plane = port["plane_offset"] if port else None
        centered = bool(port and along is not None and along <= CENTER_TOL and plane is not None and plane <= 32.0)
        if port and along is not None and along > CENTER_TOL:
            issues.append(f"endpoint is {along:.3f}u off the cell-edge center")
        if port and plane is not None and plane > 1.0:
            issues.append(f"endpoint midpoint is {plane:.3f}u off the cell boundary plane")
        if port and port["distance"] > EDGE_NEAR:
            issues.append(f"endpoint is {port['distance']:.3f}u from the nearest cell-edge center")
            centered = False

        forward = cardinal_forward(yaw)
        pointing = False
        if forward is None:
            issues.append(f"stub yaw {yaw} is not a cardinal heading")
        elif outward is not None:
            # The joint faces outward when the stub's inward direction points into the module.
            # Midpoint = origin - 32*forward, so the piece extends opposite forward.
            # Authors sometimes yaw the stub inward or outward; accept either as long as
            # the axis matches the edge.
            axis_ok = abs(forward[0] * outward[0] + forward[1] * outward[1]) == 1
            pointing = axis_ok
            if not axis_ok:
                issues.append("stub axis is not perpendicular to the nearest cell edge")

        gap = None
        gap_ok = False
        if outward is not None:
            gap = _measure_gap(mid, outward, origin, classification)
            if gap is None:
                issues.append("no internal track found within 192u of the stub inner end")
            elif gap > STUB_GAP_TOL:
                issues.append(f"gap of {gap:.3f}u between the end stub and internal track")
            else:
                gap_ok = True

        if item.ref.hidden:
            issues.append("end stub is hidden")

        dt, dt_model, dt_origin = _find_dt(mid, classification)
        audits.append(
            EndpointAudit(
                label="",
                entity_id=item.ref.entity_id,
                model=item.ref.model.split("/")[-1],
                origin=origin,
                yaw=yaw,
                midpoint=mid,
                hidden=item.ref.hidden,
                visgroups=list(item.ref.visgroups),
                source=source,
                side=side,
                cell=cell,
                outward=outward,
                heading=_heading_label(outward),
                along_edge_offset=None if along is None else round(along, 3),
                plane_offset=None if plane is None else round(plane, 3),
                centered=centered,
                pointing_outward=pointing,
                internal_gap=gap,
                gap_ok=gap_ok,
                double_track=dt,
                dt_model=dt_model,
                dt_origin=dt_origin,
                issues=issues,
            )
        )

    _assign_ab_labels(audits)
    return audits


def _assign_ab_labels(audits: list[EndpointAudit]) -> None:
    """A is the higher endpoint; equal elevations order N, W, E, S."""
    side_order = {"N": 0, "W": 1, "E": 2, "S": 3}

    def sort_key(ep: EndpointAudit) -> tuple:
        z = ep.midpoint[2]
        return (-z, side_order.get(ep.side or "", 9), ep.midpoint[0], ep.midpoint[1])

    ordered = sorted(audits, key=sort_key)
    labels = ["A", "B", "C", "D", "E", "F"]
    for index, ep in enumerate(ordered):
        ep.label = labels[index] if index < len(labels) else f"E{index}"
