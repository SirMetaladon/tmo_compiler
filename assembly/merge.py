"""Merge placed onboarded VMFs into one document.

TMO Project. Author: Metaladon.

Reuses the onboarding parser and the shared 0/90/180/270 transform library.
"""

from __future__ import annotations

from onboarding.constants import ENV_CLASSNAMES
from onboarding.placement import (
    IDAllocator,
    PlacementStats,
    collect_targetnames,
    remap_visgroups_under_parent,
    transform_entity,
    transform_solid,
)
from onboarding.vmf_ast import VMFNode

from .constants import MODULE_COLORS
from .place import PlacedModule


def _is_env(entity: VMFNode) -> bool:
    classname = (entity.get("classname") or "").lower()
    return classname in ENV_CLASSNAMES or classname.startswith("env_")


def _unhide_entity(entity: VMFNode) -> VMFNode:
    clone = entity.clone()
    return clone


def merge_modules(placed: list[PlacedModule]) -> tuple[list[VMFNode], dict]:
    id_alloc = IDAllocator()
    visgroups_root = VMFNode(name="visgroups")
    world_node = VMFNode(
        name="world",
        kvs=[
            ("id", "1"),
            ("mapversion", "1"),
            ("classname", "worldspawn"),
            ("skyname", "sky_day01_01"),
        ],
    )

    for item in placed:
        for node in item.module.nodes:
            if node.name.lower() == "world":
                for key in ("skyname", "detailmaterial", "detailvbsp", "maxpropscreenwidth"):
                    value = node.get(key)
                    if value:
                        world_node.set(key, value)
                break
        else:
            continue
        break

    out_entities: list[VMFNode] = []
    kept_env: dict[str, str] = {}
    stripped_env: list[dict] = []
    stats_by_module: list[dict] = []

    for item in placed:
        geom_nodes = item.module.nodes
        color = MODULE_COLORS[item.index % len(MODULE_COLORS)]
        parent_vg, vg_map, parent_vg_id = remap_visgroups_under_parent(
            geom_nodes, item.visgroup_name, id_alloc, color=color
        )
        visgroups_root.children.append(parent_vg)

        group_map: dict[str, str] = {}
        raw_groups: list[VMFNode] = []
        for node in geom_nodes:
            if node.name.lower() == "world":
                for child in node.children:
                    if child.name.lower() == "group":
                        old_gid = child.get("id")
                        new_gid = id_alloc.alloc_group_id()
                        if old_gid is not None:
                            group_map[old_gid] = new_gid
                        raw_groups.append(child)

        stats = PlacementStats()
        for grp in raw_groups:
            clone = grp.clone()
            old_gid = clone.get("id")
            if old_gid and old_gid in group_map:
                clone.set("id", group_map[old_gid])
            editor = clone.find_child("editor")
            if editor:
                new_kvs = []
                for key, value in editor.kvs:
                    if key.lower() == "groupid":
                        new_kvs.append((key, group_map.get(value, value)))
                    elif key.lower() == "visgroupid":
                        if value in vg_map:
                            new_kvs.append((key, vg_map[value]))
                    else:
                        new_kvs.append((key, value))
                editor.kvs = new_kvs
            world_node.children.append(clone)
            stats.groups += 1

        side_id_map: dict[str, str] = {}
        targetnames = collect_targetnames(geom_nodes)
        tf = item.transform

        for node in geom_nodes:
            if node.name.lower() != "world":
                continue
            for child in node.children:
                cl = child.name.lower()
                if cl == "solid":
                    world_node.children.append(
                        transform_solid(
                            child, tf, id_alloc, side_id_map, group_map, vg_map, parent_vg_id, stats
                        )
                    )
                    stats.solids += 1
                elif cl == "hidden":
                    hidden = VMFNode(name="hidden")
                    for hidden_child in child.children:
                        if hidden_child.name.lower() == "solid":
                            hidden.children.append(
                                transform_solid(
                                    hidden_child,
                                    tf,
                                    id_alloc,
                                    side_id_map,
                                    group_map,
                                    vg_map,
                                    parent_vg_id,
                                    stats,
                                )
                            )
                            stats.hidden_solids += 1
                        else:
                            hidden.children.append(hidden_child.clone())
                    if hidden.children:
                        world_node.children.append(hidden)

        for node in geom_nodes:
            nl = node.name.lower()
            if nl == "entity":
                if _is_env(node):
                    classname = (node.get("classname") or "").lower()
                    if classname in kept_env:
                        stripped_env.append(
                            {
                                "module": item.module.name,
                                "classname": classname,
                                "hidden": False,
                                "origin": node.get("origin"),
                            }
                        )
                        continue
                    kept_env[classname] = item.module.name
                out_entities.append(
                    transform_entity(
                        node,
                        tf,
                        id_alloc,
                        side_id_map,
                        group_map,
                        vg_map,
                        parent_vg_id,
                        item.prefix,
                        targetnames,
                        stats,
                    )
                )
                stats.entities += 1
            elif nl == "hidden":
                hidden = VMFNode(name="hidden")
                for child in node.children:
                    if child.name.lower() != "entity":
                        hidden.children.append(child.clone())
                        continue
                    if _is_env(child):
                        classname = (child.get("classname") or "").lower()
                        if classname in kept_env:
                            stripped_env.append(
                                {
                                    "module": item.module.name,
                                    "classname": classname,
                                    "hidden": True,
                                    "origin": child.get("origin"),
                                }
                            )
                            continue
                        kept_env[classname] = item.module.name
                        # Keep one usable set: promote the first hidden env entity.
                        transformed = transform_entity(
                            child,
                            tf,
                            id_alloc,
                            side_id_map,
                            group_map,
                            vg_map,
                            parent_vg_id,
                            item.prefix,
                            targetnames,
                            stats,
                        )
                        out_entities.append(_unhide_entity(transformed))
                        stats.entities += 1
                        continue
                    hidden.children.append(
                        transform_entity(
                            child,
                            tf,
                            id_alloc,
                            side_id_map,
                            group_map,
                            vg_map,
                            parent_vg_id,
                            item.prefix,
                            targetnames,
                            stats,
                        )
                    )
                    stats.hidden_entities += 1
                if hidden.children:
                    out_entities.append(hidden)

        stats_by_module.append(
            {
                "module": item.module.name,
                "solids": stats.solids,
                "hidden_solids": stats.hidden_solids,
                "sides": stats.sides,
                "displacements": stats.displacements,
                "entities": stats.entities,
                "hidden_entities": stats.hidden_entities,
            }
        )

    cameras = VMFNode(name="cameras", kvs=[("activecamera", "-1")])
    cordons = VMFNode(name="cordons", kvs=[("active", "0")])
    for item in placed:
        for node in item.module.nodes:
            if node.name.lower() == "cameras":
                cameras = node.clone()
            elif node.name.lower() == "cordons":
                cordons = node.clone()
        break

    top_nodes = [
        VMFNode(
            name="versioninfo",
            kvs=[
                ("editorversion", "400"),
                ("editorbuild", "8864"),
                ("mapversion", "1"),
                ("formatversion", "100"),
                ("prefab", "0"),
            ],
        ),
        visgroups_root,
        VMFNode(
            name="viewsettings",
            kvs=[
                ("bSnapToGrid", "1"),
                ("bShowGrid", "1"),
                ("bShowLogicalGrid", "0"),
                ("nGridSpacing", "64"),
                ("bShow3DGrid", "0"),
            ],
        ),
        world_node,
        *out_entities,
        cameras,
        cordons,
    ]
    meta = {
        "id_alloc": id_alloc,
        "kept_env_entities": kept_env,
        "stripped_env_entities": stripped_env,
        "stats": stats_by_module,
        "world": world_node,
        "visgroups": visgroups_root,
    }
    return top_nodes, meta
