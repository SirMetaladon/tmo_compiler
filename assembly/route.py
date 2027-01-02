"""Route-file schema for the TMO assembler.

TMO Project. Author: Metaladon.

AMC v4 will later write this JSON. A single chain is assembled now. The
schema already allows a tree: any step may list branches that leave a wye
or other extra end.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .constants import GRID_CELLS, HEADING_TO_DEG, ROUTE_SCHEMA


class RouteError(ValueError):
    """The route file is missing required fields or is not a supported shape."""


@dataclass
class RouteBranch:
    exit: str
    steps: list["RouteStep"]


@dataclass
class RouteStep:
    module: str
    entry: str
    exit: str | None = None
    branches: list[RouteBranch] = field(default_factory=list)


@dataclass
class Route:
    start_cell: tuple[int, int]
    start_heading: str
    start_heading_deg: int
    steps: list[RouteStep]
    source: str
    raw: dict


def parse_heading(value) -> tuple[str, int]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        deg = int(value) % 360
        if deg % 90 != 0:
            raise RouteError(f"start heading must be a multiple of 90, got {value!r}")
        label = {0: "E", 90: "N", 180: "W", 270: "S"}[deg]
        return label, deg
    if isinstance(value, str):
        key = value.strip().upper()
        if key in HEADING_TO_DEG:
            deg = HEADING_TO_DEG[key]
            label = {0: "E", 90: "N", 180: "W", 270: "S"}[deg]
            return label, deg
        try:
            return parse_heading(float(key))
        except ValueError as exc:
            raise RouteError(f"unknown start heading {value!r}") from exc
    raise RouteError(f"unknown start heading {value!r}")


def _parse_cell(value) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise RouteError("start.cell must be [x, y] on the 8x8 grid")
    try:
        x, y = int(value[0]), int(value[1])
    except (TypeError, ValueError) as exc:
        raise RouteError("start.cell values must be integers") from exc
    if not (0 <= x < GRID_CELLS and 0 <= y < GRID_CELLS):
        raise RouteError(f"start.cell {value} is outside the 8x8 grid")
    return x, y


def _parse_step(raw, path: str) -> RouteStep:
    if not isinstance(raw, dict):
        raise RouteError(f"{path} must be an object")
    module = raw.get("module")
    entry = raw.get("entry")
    if not module or not isinstance(module, str):
        raise RouteError(f"{path}.module must be a module name or onboarded path")
    if not entry or not isinstance(entry, str):
        raise RouteError(f"{path}.entry must be an end id from the module manifest")
    exit_id = raw.get("exit")
    if exit_id is not None and not isinstance(exit_id, str):
        raise RouteError(f"{path}.exit must be an end id when present")
    branches_raw = raw.get("branches") or []
    if not isinstance(branches_raw, list):
        raise RouteError(f"{path}.branches must be a list")
    branches: list[RouteBranch] = []
    for index, branch in enumerate(branches_raw):
        bpath = f"{path}.branches[{index}]"
        if not isinstance(branch, dict):
            raise RouteError(f"{bpath} must be an object")
        branch_exit = branch.get("exit") or branch.get("from")
        if not branch_exit or not isinstance(branch_exit, str):
            raise RouteError(f"{bpath}.exit must name the extra end on the parent module")
        child_steps = branch.get("steps")
        if not isinstance(child_steps, list) or not child_steps:
            raise RouteError(f"{bpath}.steps must be a non-empty list")
        branches.append(
            RouteBranch(
                exit=branch_exit,
                steps=[_parse_step(step, f"{bpath}.steps[{i}]") for i, step in enumerate(child_steps)],
            )
        )
    return RouteStep(module=module, entry=entry, exit=exit_id, branches=branches)


def load_route(path: str | Path) -> Route:
    route_path = Path(path)
    try:
        raw = json.loads(route_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RouteError(f"route file not found: {route_path}") from exc
    except json.JSONDecodeError as exc:
        raise RouteError(f"route file is not valid JSON: {route_path}") from exc
    if not isinstance(raw, dict):
        raise RouteError("route file must be a JSON object")
    schema = raw.get("schema", ROUTE_SCHEMA)
    if schema != ROUTE_SCHEMA:
        raise RouteError(f"unsupported route schema {schema!r}; expected {ROUTE_SCHEMA}")
    start = raw.get("start")
    if not isinstance(start, dict):
        raise RouteError("route.start must be an object with cell and heading")
    cell = _parse_cell(start.get("cell"))
    heading, heading_deg = parse_heading(start.get("heading"))
    steps_raw = raw.get("steps")
    if not isinstance(steps_raw, list) or not steps_raw:
        raise RouteError("route.steps must be a non-empty list")
    steps = [_parse_step(step, f"steps[{i}]") for i, step in enumerate(steps_raw)]
    return Route(
        start_cell=cell,
        start_heading=heading,
        start_heading_deg=heading_deg,
        steps=steps,
        source=str(route_path),
        raw=raw,
    )


def route_has_branches(route: Route) -> bool:
    def walk(steps: list[RouteStep]) -> bool:
        for step in steps:
            if step.branches:
                return True
            if any(walk(branch.steps) for branch in step.branches):
                return True
        return False

    return walk(route.steps)
