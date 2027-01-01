"""Directed TrakPak3 track graph and end-to-end reachability.

TMO Project onboarding. Author: Metaladon.

A module is valid only when every entrance has a direct path to every other
entrance: a train can travel between any two ends without stopping and
backing up. Plain track is bidirectional. A switch lets a train run between
the points and either leg, but not from one heel to the other without
reversing at the frog.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .constants import TRACK_IGNORE_TOKENS, TRACK_MODEL_TOKEN
from .inventory import Inventory
from .stubs import EndpointAudit

OFFSET_RE = re.compile(
    r"([+-]\d+(?:\.\d+)?)x([+-]?\d+(?:\.\d+)?)(?:x([+-]?\d+(?:\.\d+)?))?"
)
JOIN_TOL = 2.0


@dataclass
class TrackPiece:
    entity_id: str | None
    model: str
    origin: tuple[float, float, float]
    yaw: float
    ports: list[tuple[float, float, float]]
    kind: str
    parsed: bool


@dataclass
class PairResult:
    start: str
    end: str
    status: str
    reason: str


@dataclass
class ReachabilityReport:
    pairs: list[PairResult] = field(default_factory=list)
    unparsed_models: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if not self.pairs:
            return "N/A"
        statuses = {pair.status for pair in self.pairs}
        if statuses == {"N/A"}:
            return "N/A"
        if "FAIL" in statuses:
            return "FAIL"
        if "UNKNOWN" in statuses:
            return "UNKNOWN"
        return "PASS"


def _rotate(dx: float, dy: float, yaw: float) -> tuple[float, float]:
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    return (dx * c - dy * s, dx * s + dy * c)


def _is_running_track(model: str) -> bool:
    lowered = model.lower()
    if TRACK_MODEL_TOKEN not in lowered:
        return False
    return not any(token in lowered for token in TRACK_IGNORE_TOKENS)


def model_offsets(model: str) -> list[tuple[float, float, float]]:
    name = model.replace("\\", "/").split("/")[-1]
    offsets = []
    for match in OFFSET_RE.finditer(name):
        offsets.append((
            float(match.group(1)),
            float(match.group(2)),
            float(match.group(3) or 0.0),
        ))
    return offsets


def _ports_for_sign(origin, yaw, offsets, sign: float) -> list[tuple[float, float, float]]:
    ports = [origin]
    for dx, dy, dz in offsets:
        rx, ry = _rotate(sign * dx, sign * dy, yaw)
        ports.append((origin[0] + rx, origin[1] + ry, origin[2] + sign * dz))
    return ports


def _is_running_track_entity(model: str) -> bool:
    return _is_running_track(model)


def build_pieces(inventory: Inventory) -> tuple[list[TrackPiece], list[str]]:
    raw = []
    unparsed: list[str] = []
    for entity in inventory.entities:
        if entity.hidden or not _is_running_track_entity(entity.model):
            continue
        if entity.origin is None or entity.angles is None:
            unparsed.append(entity.model or entity.classname)
            continue
        offsets = model_offsets(entity.model)
        name = entity.model.replace("\\", "/").split("/")[-1]
        rail_like = name.lower().startswith(("s0", "a0", "a1", "a2", "t0", "t1", "t2", "m0", "x0", "x1", "w0", "d0", "b0"))
        if not offsets and not rail_like:
            continue
        if not offsets:
            unparsed.append(name)
        raw.append((entity, name, offsets))

    candidates = []
    for entity, name, offsets in raw:
        yaw = entity.angles[1]
        candidates.append((
            entity,
            name,
            offsets,
            _ports_for_sign(entity.origin, yaw, offsets, 1.0),
            _ports_for_sign(entity.origin, yaw, offsets, -1.0),
        ))
    chosen: list[list[tuple[float, float, float]] | None] = [None] * len(candidates)
    anchors = [entity.origin for entity, _name, _offsets, _plus, _minus in candidates]

    def score(ports: list[tuple[float, float, float]], index: int) -> int:
        origin = candidates[index][0].origin
        hits = 0
        foreign = []
        for other_index, (entity, _name, _piece_offsets, _plus, _minus) in enumerate(candidates):
            if other_index == index:
                continue
            foreign.append(entity.origin)
            if chosen[other_index]:
                foreign.extend(chosen[other_index])
        for port in ports[1:]:
            if any(math.dist(port, other) <= 8.0 for other in foreign):
                hits += 1
        return hits

    for _ in range(3):
        for index, (entity, _name, _piece_offsets, plus, minus) in enumerate(candidates):
            chosen[index] = minus if score(minus, index) > score(plus, index) else plus

    pieces: list[TrackPiece] = []
    for index, (entity, name, offsets, _plus, _minus) in enumerate(candidates):
        ports = chosen[index] or [entity.origin]
        pieces.append(
            TrackPiece(
                entity_id=entity.entity_id,
                model=name,
                origin=entity.origin,
                yaw=entity.angles[1],
                ports=ports,
                kind="switch" if len(offsets) >= 2 else "plain",
                parsed=bool(offsets),
            )
        )
    return pieces, unparsed


def _near(a: tuple[float, float, float], b: tuple[float, float, float], tol: float = JOIN_TOL) -> bool:
    return math.dist(a, b) <= tol


def _allowed_exits(piece: TrackPiece, arrived_port: int) -> list[int]:
    if piece.kind != "switch":
        return [index for index in range(len(piece.ports)) if index != arrived_port]
    if arrived_port == 0:
        return list(range(1, len(piece.ports)))
    return [0]


def _attach_endpoint(endpoint: EndpointAudit, pieces: list[TrackPiece]) -> tuple[int, int] | None:
    best = None
    for piece_index, piece in enumerate(pieces):
        for port_index, port in enumerate(piece.ports):
            dist = min(math.dist(port, endpoint.midpoint), math.dist(port, endpoint.origin))
            if dist <= 96.0 and (best is None or dist < best[0]):
                best = (dist, piece_index, port_index)
    if best is None:
        return None
    return best[1], best[2]


def _can_travel(pieces: list[TrackPiece], start: tuple[int, int], goal: tuple[int, int]) -> bool:
    stack = [(start[0], start[1], None)]
    seen: set[tuple[int, int, int | None]] = set()
    while stack:
        piece_index, port_index, prev_piece = stack.pop()
        state = (piece_index, port_index, prev_piece)
        if state in seen:
            continue
        seen.add(state)
        if piece_index == goal[0] and _near(
            pieces[piece_index].ports[port_index], pieces[goal[0]].ports[goal[1]], 96.0
        ):
            return True
        piece = pieces[piece_index]
        here = piece.ports[port_index]
        if prev_piece != piece_index:
            for exit_port in _allowed_exits(piece, port_index):
                stack.append((piece_index, exit_port, piece_index))
        for other_index, other in enumerate(pieces):
            if other_index == piece_index or other_index == prev_piece:
                continue
            for other_port, other_point in enumerate(other.ports):
                if _near(here, other_point, 8.0):
                    stack.append((other_index, other_port, piece_index))
    return False


def check_reachability(inventory: Inventory, endpoints: list[EndpointAudit]) -> ReachabilityReport:
    report = ReachabilityReport()
    if len(endpoints) <= 1:
        report.pairs.append(
            PairResult(
                start=endpoints[0].label if endpoints else "-",
                end="-",
                status="N/A",
                reason="single-end module; pairwise travel is not required",
            )
        )
        return report

    pieces, unparsed = build_pieces(inventory)
    report.unparsed_models = sorted(set(unparsed))
    attached = {ep.label: _attach_endpoint(ep, pieces) for ep in endpoints}

    for i, start_ep in enumerate(endpoints):
        for end_ep in endpoints[i + 1 :]:
            start_at = attached[start_ep.label]
            end_at = attached[end_ep.label]
            if start_at is None or end_at is None:
                status = "UNKNOWN" if unparsed else "FAIL"
                missing = start_ep.label if start_at is None else end_ep.label
                reason = f"could not attach endpoint {missing} to the track graph"
                if unparsed:
                    reason += f"; unparsed models include {unparsed[0]}"
                report.pairs.append(PairResult(start_ep.label, end_ep.label, status, reason))
                continue
            forward = _can_travel(pieces, start_at, end_at)
            backward = _can_travel(pieces, end_at, start_at)
            if forward and backward:
                report.pairs.append(
                    PairResult(start_ep.label, end_ep.label, "PASS", "direct path in both directions without reversing")
                )
            elif unparsed:
                report.pairs.append(
                    PairResult(
                        start_ep.label,
                        end_ep.label,
                        "UNKNOWN",
                        "no confirmed direct path; unparsed models: " + ", ".join(unparsed[:4]),
                    )
                )
            else:
                missing = []
                if not forward:
                    missing.append(f"{start_ep.label}->{end_ep.label}")
                if not backward:
                    missing.append(f"{end_ep.label}->{start_ep.label}")
                report.pairs.append(
                    PairResult(
                        start_ep.label,
                        end_ep.label,
                        "FAIL",
                        "no direct path without reversing: " + ", ".join(missing),
                    )
                )
    return report
