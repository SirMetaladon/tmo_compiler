"""Write standard TMO visgroups onto an onboarded VMF.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

from .classify import Classification
from .constants import TMO_VISGROUPS
from .inventory import max_object_id
from .stubs import EndpointAudit
from .vmf_ast import VMFNode


def _ensure_visgroups_node(nodes: list[VMFNode]) -> VMFNode:
    for node in nodes:
        if node.name.lower() == "visgroups":
            return node
    vg = VMFNode(name="visgroups")
    # Keep visgroups near the top, after versioninfo when present.
    insert_at = 1 if nodes and nodes[0].name.lower() == "versioninfo" else 0
    nodes.insert(insert_at, vg)
    return vg


def _existing_visgroup_ids(vg_root: VMFNode) -> dict[str, str]:
    found: dict[str, str] = {}

    def walk(node: VMFNode) -> None:
        if node.name.lower() == "visgroup":
            name = (node.get("name") or "").lower()
            vid = node.get("visgroupid")
            if name and vid:
                found[name] = vid
        for child in node.children:
            walk(child)

    walk(vg_root)
    return found


def _ensure_editor(node: VMFNode) -> VMFNode:
    editor = node.find_child("editor")
    if editor:
        return editor
    editor = VMFNode(name="editor")
    node.children.append(editor)
    return editor


def assign_visgroup(node: VMFNode, visgroup_id: str) -> None:
    editor = _ensure_editor(node)
    if visgroup_id not in editor.get_all("visgroupid"):
        editor.kvs.append(("visgroupid", visgroup_id))


def ensure_named_visgroup(nodes: list[VMFNode], name: str, color: str) -> str:
    vg_root = _ensure_visgroups_node(nodes)
    existing = _existing_visgroup_ids(vg_root)
    if name.lower() in existing:
        return existing[name.lower()]
    vid = str(max_object_id(nodes) + 1)
    vg_root.children.append(
        VMFNode(name="visgroup", kvs=[("name", name), ("visgroupid", vid), ("color", color)])
    )
    return vid


def ensure_tmo_visgroups(nodes: list[VMFNode]) -> dict[str, str]:
    vg_root = _ensure_visgroups_node(nodes)
    existing = _existing_visgroup_ids(vg_root)
    next_id = max_object_id(nodes) + 1
    ids: dict[str, str] = {}
    for name, color in TMO_VISGROUPS:
        key = name.lower()
        if key in existing:
            ids[name] = existing[key]
            continue
        vid = str(next_id)
        next_id += 1
        vg_root.children.append(
            VMFNode(
                name="visgroup",
                kvs=[("name", name), ("visgroupid", vid), ("color", color)],
            )
        )
        ids[name] = vid
    return ids


def annotate_module(
    nodes: list[VMFNode],
    classification: Classification,
    endpoints: list[EndpointAudit],
) -> dict[str, str]:
    ids = ensure_tmo_visgroups(nodes)
    stub_ids = {ep.entity_id: ep.label for ep in endpoints if ep.entity_id}
    dt_origins = {
        ep.label: ep.dt_origin
        for ep in endpoints
        if ep.double_track and ep.dt_origin is not None
    }

    for item in classification.solids:
        role = item.role
        if role.startswith("shell"):
            assign_visgroup(item.ref.node, ids["tmo_shell"])
        elif role in ("temp_candidate", "temp"):
            assign_visgroup(item.ref.node, ids["tmo_temp"])
        elif item.ref.owner == "world":
            assign_visgroup(item.ref.node, ids["tmo_content"])

    for item in classification.entities:
        entity = item.ref
        if entity.entity_id in stub_ids:
            label = stub_ids[entity.entity_id]
            key = f"tmo_stub_{label}"
            if key not in ids:
                ids.update(ensure_tmo_visgroups(nodes))
                if key not in ids:
                    vg_ids = ensure_named_visgroup(nodes, key, "220 80 80")
                    ids[key] = vg_ids
            assign_visgroup(entity.node, ids.get(key, ids["tmo_content"]))
            continue
        if item.role == "env":
            assign_visgroup(entity.node, ids["tmo_env"])
            continue
        if item.role == "dtconn_candidate" and entity.origin is not None:
            assigned = False
            for label, origin in dt_origins.items():
                if origin and all(abs(a - b) < 0.2 for a, b in zip(entity.origin, origin)):
                    key = f"tmo_dtconn_{label}"
                    if key not in ids:
                        ids[key] = ensure_named_visgroup(nodes, key, "180 80 220")
                    assign_visgroup(entity.node, ids.get(key, ids["tmo_content"]))
                    assigned = True
                    break
            if assigned:
                continue
        assign_visgroup(entity.node, ids["tmo_content"])

    return ids
