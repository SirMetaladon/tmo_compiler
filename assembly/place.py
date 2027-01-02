"""Solve 0/90/180/270 placements from manifest endpoints.

TMO Project. Author: Metaladon.

Each module is rotated so its entry faces the previous exit, then translated
so the two endpoints meet in X/Y/Z. The first module's entry cell is placed
on the route start cell, with that entry facing the start heading.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from onboarding.placement import Transform

from .catalog import Endpoint, OnboardedModule
from .constants import JOINT_TOL
from .geometry import (
    cell_rect,
    grid_cell_rect,
    opposite,
    rect_center,
    rect_overlap,
    rotate_outward,
    rotation_to_face,
    transform_bbox,
    transform_rect,
    z_separated,
)
from .route import Route, RouteError, RouteStep, route_has_branches


@dataclass
class PlacedModule:
    index: int
    module: OnboardedModule
    prefix: str
    visgroup_name: str
    rot_z_deg: int
    translation: tuple[float, float, float]
    transform: Transform
    entry: Endpoint
    exit: Endpoint | None
    entry_world: tuple[float, float, float]
    exit_world: tuple[float, float, float] | None
    entry_outward_world: tuple[int, int]
    exit_outward_world: tuple[int, int] | None
    occupied_cells: list[tuple[float, float, float, float]]
    cell_z: tuple[float, float]
    frame_world: tuple[float, float, float, float, float, float]


@dataclass
class Joint:
    index: int
    from_index: int
    to_index: int
    from_end: str
    to_end: str
    from_pos: tuple[float, float, float]
    to_pos: tuple[float, float, float]
    delta: tuple[float, float, float]
    distance: float
    from_outward: tuple[int, int]
    to_outward: tuple[int, int]
    normals_opposite: bool
    from_double_track: bool
    to_double_track: bool


@dataclass
class PlacementPlan:
    modules: list[PlacedModule] = field(default_factory=list)
    joints: list[Joint] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _choose_exit(module: OnboardedModule, step: RouteStep, entry: Endpoint, is_first: bool) -> Endpoint | None:
    if step.exit:
        if step.exit not in module.endpoints:
            raise RouteError(f"{module.name}: exit {step.exit!r} is not in the manifest")
        chosen = module.endpoints[step.exit]
        if chosen.label == entry.label and len(module.endpoints) > 1:
            raise RouteError(f"{module.name}: exit {step.exit!r} is the same as the entry")
        return chosen
    unused = [ep for ep in module.endpoints.values() if ep.label != entry.label]
    if not unused:
        # Staging module: the only end is both the start connection and the exit.
        return entry
    if len(unused) == 1:
        return unused[0]
    labels = ", ".join(sorted(ep.label for ep in unused))
    raise RouteError(
        f"{module.name}: more than one unused end ({labels}). Set exit on the step, "
        "or add branches for the extra ends."
    )


def _transform_endpoint(ep: Endpoint, tf: Transform) -> tuple[tuple[float, float, float], tuple[int, int]]:
    pos = tf.apply_point(*ep.pos)
    outward = rotate_outward(ep.outward, tf.norm_rot)
    return pos, outward


def _occupied(module: OnboardedModule, tf: Transform) -> list[tuple[float, float, float, float]]:
    return [transform_rect(cell_rect(ix, iy), tf) for ix, iy in module.cells]


def solve_placement(
    route: Route,
    modules: list[OnboardedModule],
    clearance: float,
) -> PlacementPlan:
    if route_has_branches(route):
        raise RouteError(
            "this route has branches. The schema accepts a tree, but this assembler "
            "currently places a single chain only."
        )
    if len(route.steps) != len(modules):
        raise RouteError("each route step needs a loaded module")

    plan = PlacementPlan()
    prev: PlacedModule | None = None

    for index, (step, module) in enumerate(zip(route.steps, modules)):
        if step.entry not in module.endpoints:
            available = ", ".join(sorted(module.endpoints))
            raise RouteError(f"{module.name}: entry {step.entry!r} is not in the manifest ({available})")
        entry = module.endpoints[step.entry]
        exit_ep = _choose_exit(module, step, entry, is_first=index == 0)

        if index == 0:
            rot = rotation_to_face(entry.heading, route.start_heading)
            rot_only = Transform(rot_z_deg=rot)
            entry_cell = transform_rect(cell_rect(*entry.cell), rot_only)
            target = grid_cell_rect(*route.start_cell)
            ecx, ecy = rect_center(entry_cell)
            tcx, tcy = rect_center(target)
            tf = Transform(rot_z_deg=rot, translation=(tcx - ecx, tcy - ecy, 0.0))
        else:
            assert prev is not None and prev.exit is not None and prev.exit_world is not None
            assert prev.exit_outward_world is not None
            needed = opposite(prev.exit_outward_world)
            needed_heading = {(1, 0): "E", (-1, 0): "W", (0, 1): "N", (0, -1): "S"}[needed]
            rot = rotation_to_face(entry.heading, needed_heading)
            rot_only = Transform(rot_z_deg=rot)
            rotated_entry = rot_only.apply_point(*entry.pos)
            tf = Transform(
                rot_z_deg=rot,
                translation=(
                    prev.exit_world[0] - rotated_entry[0],
                    prev.exit_world[1] - rotated_entry[1],
                    prev.exit_world[2] - rotated_entry[2],
                ),
            )

        entry_world, entry_out = _transform_endpoint(entry, tf)
        exit_world = exit_out = None
        if exit_ep is not None:
            exit_world, exit_out = _transform_endpoint(exit_ep, tf)

        frame_world = transform_bbox(module.frame_bbox, tf)
        placed = PlacedModule(
            index=index,
            module=module,
            prefix=f"m{index + 1:02d}_{module.slug}_",
            visgroup_name=f"{index + 1:02d}_{module.slug}",
            rot_z_deg=tf.norm_rot,
            translation=tf.translation,
            transform=tf,
            entry=entry,
            exit=exit_ep,
            entry_world=entry_world,
            exit_world=exit_world,
            entry_outward_world=entry_out,
            exit_outward_world=exit_out,
            occupied_cells=_occupied(module, tf),
            cell_z=(frame_world[2], frame_world[5]),
            frame_world=frame_world,
        )
        plan.modules.append(placed)

        if prev is not None and prev.exit_world is not None and prev.exit_outward_world is not None:
            delta = (
                entry_world[0] - prev.exit_world[0],
                entry_world[1] - prev.exit_world[1],
                entry_world[2] - prev.exit_world[2],
            )
            distance = (delta[0] ** 2 + delta[1] ** 2 + delta[2] ** 2) ** 0.5
            opp = (
                prev.exit_outward_world[0] == -entry_out[0]
                and prev.exit_outward_world[1] == -entry_out[1]
            )
            joint = Joint(
                index=len(plan.joints) + 1,
                from_index=prev.index,
                to_index=placed.index,
                from_end=prev.exit.label if prev.exit else prev.entry.label,
                to_end=entry.label,
                from_pos=prev.exit_world,
                to_pos=entry_world,
                delta=delta,
                distance=distance,
                from_outward=prev.exit_outward_world,
                to_outward=entry_out,
                normals_opposite=opp,
                from_double_track=bool(prev.exit.double_track) if prev.exit else False,
                to_double_track=entry.double_track,
            )
            plan.joints.append(joint)
            if distance > JOINT_TOL:
                plan.errors.append(
                    f"joint {joint.index} {prev.module.name}->{module.name} is {distance:.3f}u apart"
                )
            if not opp:
                plan.errors.append(
                    f"joint {joint.index} headings are not opposite: "
                    f"{prev.exit_outward_world} vs {entry_out}"
                )
        prev = placed

    _check_overlaps(plan, clearance)
    return plan


def _check_overlaps(plan: PlacementPlan, clearance: float) -> None:
    mods = plan.modules
    for i in range(len(mods)):
        for j in range(i + 1, len(mods)):
            a, b = mods[i], mods[j]
            for ca in a.occupied_cells:
                for cb in b.occupied_cells:
                    overlap = rect_overlap(ca, cb, eps=8.0)
                    if not overlap:
                        continue
                    if z_separated(a.cell_z, b.cell_z, clearance):
                        plan.warnings.append(
                            f"{a.module.name} and {b.module.name} share XY cells but are "
                            f"separated vertically by at least {clearance:g}u"
                        )
                        continue
                    plan.errors.append(
                        f"{a.module.name} and {b.module.name} occupy the same cell "
                        f"(overlap {overlap[0]:.1f} x {overlap[1]:.1f}) without "
                        f"{clearance:g}u vertical clearance"
                    )
                    break
                else:
                    continue
                break
