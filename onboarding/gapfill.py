"""Fill exact 8-unit stub gaps on the onboarded copy.

TMO Project onboarding. Author: Metaladon.

trakpak3_rsg stock straights start at 32 units. No s0008 model was found in
that naming scheme. The filler model path is therefore a config value. When
it is empty, 8u gaps stay reported and unfilled.
"""

from __future__ import annotations

import math

from .inventory import max_object_id
from .placement import fmt_num
from .stubs import EndpointAudit
from .vmf_ast import VMFNode

GAP_FILL_TARGET = 8.0
GAP_FILL_TOL = 0.51


def gap_needs_filler(gap: float | None) -> bool:
    return gap is not None and abs(gap - GAP_FILL_TARGET) <= GAP_FILL_TOL


def _yaw_away_from(start: tuple[float, float, float], target: tuple[float, float, float]) -> float:
    # Track pieces extend opposite the entity forward vector, so forward
    # points away from the far joint.
    dx = start[0] - target[0]
    dy = start[1] - target[1]
    yaw = math.degrees(math.atan2(dy, dx)) % 360.0
    return yaw


def insert_gap_filler(
    nodes: list[VMFNode],
    origin: tuple[float, float, float],
    yaw: float,
    model: str,
) -> str:
    next_id = max_object_id(nodes) + 1
    entity = VMFNode(
        name="entity",
        kvs=[
            ("id", str(next_id)),
            ("classname", "prop_static"),
            ("model", model),
            ("origin", f"{fmt_num(origin[0])} {fmt_num(origin[1])} {fmt_num(origin[2])}"),
            ("angles", f"0 {fmt_num(yaw)} 0"),
            ("solid", "6"),
        ],
        children=[VMFNode(name="editor", kvs=[("visgroupshown", "1"), ("visgroupautoshown", "1")])],
    )
    nodes.append(entity)
    return str(next_id)


def fill_eight_unit_gaps(
    nodes: list[VMFNode],
    endpoints: list[EndpointAudit],
    filler_model: str,
) -> list[str]:
    log: list[str] = []
    needed = [ep for ep in endpoints if gap_needs_filler(ep.internal_gap)]
    if not needed:
        return log
    if not filler_model:
        for ep in needed:
            log.append(
                f"TODO: endpoint {ep.label} has an {ep.internal_gap:.3f}u gap that needs an "
                "8-unit filler; set gap_filler_model or TMO_GAP_FILLER_MODEL"
            )
        return log

    for ep in needed:
        if ep.outward is None:
            log.append(f"skipped 8u fill at endpoint {ep.label}: outward direction unknown")
            continue
        inward_end = (
            ep.midpoint[0] - 32.0 * ep.outward[0],
            ep.midpoint[1] - 32.0 * ep.outward[1],
            ep.midpoint[2],
        )
        track_joint = (
            inward_end[0] - ep.internal_gap * ep.outward[0],
            inward_end[1] - ep.internal_gap * ep.outward[1],
            inward_end[2],
        )
        yaw = _yaw_away_from(inward_end, track_joint)
        entity_id = insert_gap_filler(nodes, inward_end, yaw, filler_model)
        log.append(
            f"filled {ep.internal_gap:.3f}u gap at endpoint {ep.label} with {filler_model} "
            f"as entity id {entity_id}"
        )
    return log
