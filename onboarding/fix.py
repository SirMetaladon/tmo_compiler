"""Safe, logged repairs applied only to the onboarded VMF copy.

TMO Project onboarding. Author: Metaladon.

Track gaps and off-center endpoints are reported, not auto-moved. Moving
running rail without a human review can break a module's authored alignment.
"""

from __future__ import annotations

from .classify import Classification, has_sky
from .constants import CANONICAL_ORIGIN_DOC, TEMP_OUTSIDE
from .grid import ModuleFrame
from .inventory import Inventory, bbox_size, module_slug
from .placement import (
    KNOWN_NAME_REF_KEYS,
    NEVER_NAME_REF_KEYS,
    SPECIAL_IO_TARGETS,
    collect_targetnames,
)
from .stubs import EndpointAudit
from .transform import translate_nodes_inplace
from .vmf_ast import VMFNode


def clone_nodes(nodes: list[VMFNode]) -> list[VMFNode]:
    return [node.clone() for node in nodes]


def _remove_child(parent: VMFNode, child: VMFNode) -> bool:
    for index, current in enumerate(parent.children):
        if current is child:
            del parent.children[index]
            return True
    return False


def _world_hidden(world: VMFNode) -> VMFNode:
    for child in world.children:
        if child.name.lower() == "hidden":
            return child
    hidden = VMFNode(name="hidden")
    world.children.append(hidden)
    return hidden


def _top_hidden(nodes: list[VMFNode]) -> VMFNode:
    for node in nodes:
        if node.name.lower() == "hidden":
            return node
    hidden = VMFNode(name="hidden")
    nodes.append(hidden)
    return hidden


def hide_world_solid(inv: Inventory, solid_node: VMFNode) -> bool:
    world = inv.world
    if world is None:
        return False
    if _remove_child(world, solid_node):
        _world_hidden(world).children.append(solid_node)
        return True
    for child in world.children:
        if child.name.lower() == "hidden" and _remove_child(child, solid_node):
            return True
    return False


def unhide_world_solid(inv: Inventory, solid_node: VMFNode, container: VMFNode) -> bool:
    world = inv.world
    if world is None:
        return False
    if container is world:
        return True
    if _remove_child(container, solid_node):
        world.children.append(solid_node)
        return True
    return False


def remove_world_solid(inv: Inventory, solid_node: VMFNode, container: VMFNode) -> bool:
    if _remove_child(container, solid_node):
        return True
    world = inv.world
    if world and _remove_child(world, solid_node):
        return True
    return False


def unhide_entity(nodes: list[VMFNode], entity: VMFNode, container: VMFNode | None) -> bool:
    if container is None:
        return True
    if _remove_child(container, entity):
        nodes.append(entity)
        return True
    return False


def hide_entity(nodes: list[VMFNode], entity: VMFNode) -> bool:
    for index, node in enumerate(nodes):
        if node is entity:
            del nodes[index]
            _top_hidden(nodes).children.append(entity)
            return True
    return False


def _overflow_xy(box, frame_bbox) -> float:
    x0, y0, _, x1, y1, _ = frame_bbox
    return max(x0 - box[0], y0 - box[1], box[3] - x1, box[4] - y1, 0.0)


def apply_fixes(
    nodes: list[VMFNode],
    inv: Inventory,
    classification: Classification,
    frame: ModuleFrame,
    endpoints: list[EndpointAudit],
    module_name: str,
) -> list[str]:
    log: list[str] = []
    if frame.frame_bbox is None or frame.snapped_min is None:
        log.append("skipped fixes: module frame could not be derived")
        return log

    # Unhide classified shell so the onboarded copy has a visible seal.
    for item in classification.solids:
        if item.role.startswith("shell") and item.ref.hidden and item.ref.owner == "world":
            if unhide_world_solid(inv, item.ref.node, item.ref.container):
                log.append(f"unhid shell solid id {item.ref.solid_id} ({item.role})")

    # Hide skybox extras that stick outside the snapped 4080 frame.
    for item in classification.solids:
        if not item.ref.bbox or not has_sky(item.ref.materials):
            continue
        overflow = _overflow_xy(item.ref.bbox, frame.frame_bbox)
        if overflow > 0.5:
            if hide_world_solid(inv, item.ref.node):
                log.append(
                    f"hid shell extra solid id {item.ref.solid_id} "
                    f"({overflow:.3f}u outside the snapped frame)"
                )

    # Remove temporary extension blocks outside the cell.
    for item in classification.solids:
        if item.ref.owner != "world" or item.ref.bbox is None:
            continue
        if item.role.startswith("shell"):
            continue
        overflow = _overflow_xy(item.ref.bbox, frame.frame_bbox)
        dx, dy, _ = bbox_size(item.ref.bbox)
        measure = any("dev_measure" in mat for mat in item.ref.materials)
        temporary = item.role == "temp_candidate" or measure
        if temporary and overflow >= TEMP_OUTSIDE and (max(dx, dy) >= 512.0 or measure):
            if remove_world_solid(inv, item.ref.node, item.ref.container):
                log.append(
                    f"removed temporary block solid id {item.ref.solid_id} "
                    f"({overflow:.3f}u outside, size {dx:.1f}x{dy:.1f})"
                )

    stub_ids = {ep.entity_id for ep in endpoints}
    for item in classification.entities:
        if item.ref.entity_id in stub_ids and item.ref.hidden:
            if unhide_entity(nodes, item.ref.node, item.ref.container):
                log.append(f"unhid end stub entity id {item.ref.entity_id}")

    for item in classification.entities:
        if item.role == "env" and not item.ref.hidden:
            if hide_entity(nodes, item.ref.node):
                log.append(f"moved environment entity {item.ref.classname} id {item.ref.entity_id} into a hidden group")

    prefix = f"tmo_{module_slug(module_name)}_"
    renamed = _prefix_generic_names(nodes, prefix, module_slug(module_name))
    if renamed:
        log.append(f"prefixed {renamed} generic entity names with {prefix}")

    dx = -frame.snapped_min[0]
    dy = -frame.snapped_min[1]
    if abs(dx) > 1e-6 or abs(dy) > 1e-6:
        translate_nodes_inplace(nodes, dx, dy, 0.0)
        log.append(f"translated module by ({dx:.3f}, {dy:.3f}, 0) so the frame min corner is at 0,0")
    else:
        log.append("module frame min corner already at 0,0; no translation applied")
    log.append(CANONICAL_ORIGIN_DOC)
    return log


def _already_prefixed(name: str, slug: str) -> bool:
    lowered = name.lower()
    return lowered.startswith("tmo_") or lowered.startswith(slug) or slug[:4] in lowered


def _prefix_generic_names(nodes: list[VMFNode], prefix: str, slug: str) -> int:
    names = collect_targetnames(nodes)
    rename = {name for name in names if name and not _already_prefixed(name, slug)}
    if not rename:
        return 0

    def rewrite_entity(entity: VMFNode) -> None:
        new_kvs: list[tuple[str, str]] = []
        for key, value in entity.kvs:
            kl = key.lower()
            if kl == "targetname" and value in rename:
                value = prefix + value
            elif value in rename and kl not in NEVER_NAME_REF_KEYS:
                if kl in KNOWN_NAME_REF_KEYS or value in names:
                    if value.lower() not in SPECIAL_IO_TARGETS:
                        value = prefix + value
            new_kvs.append((key, value))
        entity.kvs = new_kvs
        for child in entity.children:
            if child.name.lower() != "connections":
                continue
            new_conn: list[tuple[str, str]] = []
            for ck, cv in child.kvs:
                sep = "\x1b" if "\x1b" in cv else ","
                parts = cv.split(sep)
                if parts and parts[0] in rename:
                    parts[0] = prefix + parts[0]
                new_conn.append((ck, sep.join(parts)))
            child.kvs = new_conn

    for node in nodes:
        if node.name.lower() == "entity":
            rewrite_entity(node)
        elif node.name.lower() == "hidden":
            for child in node.children:
                if child.name.lower() == "entity":
                    rewrite_entity(child)
    return len(rename)
