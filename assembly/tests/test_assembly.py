"""Synthetic and optional real-module tests for the TMO assembler.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from assembly.cli import main
from assembly.pipeline import assemble_route
from assembly.route import RouteError, load_route
from assembly.settings import resolve_vmf_root
from onboarding.vmf_ast import parse_vmf_file


def _side(sid: int, plane: str, material: str) -> str:
    return (
        "side\n{\n"
        f'\t"id" "{sid}"\n'
        f'\t"plane" "{plane}"\n'
        f'\t"material" "{material}"\n'
        '\t"uaxis" "[1 0 0 0] 0.25"\n'
        '\t"vaxis" "[0 -1 0 0] 0.25"\n'
        '\t"rotation" "0"\n'
        '\t"lightmapscale" "16"\n'
        '\t"smoothing_groups" "0"\n'
        "}\n"
    )


def _box(solid_id: int, x0, y0, z0, x1, y1, z1, material: str, visgroup: int) -> str:
    planes = [
        f"({x0} {y1} {z1}) ({x1} {y1} {z1}) ({x1} {y0} {z1})",
        f"({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0})",
        f"({x0} {y1} {z1}) ({x0} {y0} {z1}) ({x0} {y0} {z0})",
        f"({x1} {y1} {z0}) ({x1} {y0} {z0}) ({x1} {y0} {z1})",
        f"({x1} {y1} {z1}) ({x0} {y1} {z1}) ({x0} {y1} {z0})",
        f"({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y0} {z0})",
    ]
    sides = "".join(_side(solid_id * 10 + i, plane, material) for i, plane in enumerate(planes, start=1))
    return (
        f"solid\n{{\n\t\"id\" \"{solid_id}\"\n{sides}"
        f'\teditor\n\t{{\n\t\t"visgroupid" "{visgroup}"\n\t\t"visgroupshown" "1"\n\t\t"visgroupautoshown" "1"\n\t}}\n}}\n'
    )


def _stub(eid: int, origin: str, yaw: float, visgroup: int) -> str:
    return (
        "entity\n{\n"
        f'\t"id" "{eid}"\n'
        '\t"classname" "prop_static"\n'
        f'\t"origin" "{origin}"\n'
        f'\t"angles" "0 {yaw} 0"\n'
        '\t"model" "models/trakpak3_rsg/straights/s0064_0fw_0pg_+0064x00000x0000.mdl"\n'
        f'\teditor\n\t{{\n\t\t"visgroupid" "{visgroup}"\n\t\t"visgroupshown" "1"\n\t\t"visgroupautoshown" "1"\n\t}}\n'
        "}\n"
    )


def write_onboarded_cell(
    folder: Path,
    stem: str,
    *,
    ends: str,
    ceiling: float = 512.0,
    east_z: float = 32.0,
    west_z: float = 32.0,
    gap: float = 0.0,
) -> None:
    """One 4080 cell, floor at Z=0, shell visgroups, optional east/west ends."""
    solids = [
        _box(1, 0, 0, 0, 4080, 4080, 16, "tools/toolsnodraw", 1),
        _box(2, 0, 0, ceiling - 16, 4080, 4080, ceiling, "tools/toolsskybox", 1),
        _box(3, 0, 0, 16, 16, 4080, ceiling - 16, "tools/toolsskybox", 1),
        _box(4, 4064, 0, 16, 4080, 4080, ceiling - 16, "tools/toolsskybox", 1),
        _box(5, 0, 0, 16, 4080, 16, ceiling - 16, "tools/toolsskybox", 1),
        _box(6, 0, 4064, 16, 4080, 4080, ceiling - 16, "tools/toolsskybox", 1),
    ]
    entities = [
        "entity\n{\n\t\"id\" \"20\"\n\t\"classname\" \"light_environment\"\n\t\"origin\" \"64 64 64\"\n"
        '\teditor\n\t{\n\t\t"visgroupid" "4"\n\t}\n}\n'
    ]
    endpoints = []
    if "W" in ends:
        entities.append(_stub(10, f"-32 2040 {west_z}", 180, 2))
        endpoints.append(
            {
                "label": "A" if west_z >= east_z or "E" not in ends else "B",
                "pos": [0.0, 2040.0, west_z],
                "origin": [-32.0, 2040.0, west_z],
                "yaw": 180,
                "heading": "W",
                "z": west_z,
                "side": "W",
                "cell": [0, 0],
                "outward": [-1, 0],
                "internal_gap": gap,
                "double_track": False,
            }
        )
    if "E" in ends:
        entities.append(_stub(11, f"4112 2040 {east_z}", 0, 3))
        endpoints.append(
            {
                "label": "A" if "W" not in ends or east_z >= west_z else "B",
                "pos": [4080.0, 2040.0, east_z],
                "origin": [4112.0, 2040.0, east_z],
                "yaw": 0,
                "heading": "E",
                "z": east_z,
                "side": "E",
                "cell": [0, 0],
                "outward": [1, 0],
                "internal_gap": gap,
                "double_track": False,
            }
        )
    # Relabel A/B the same way onboarding does: higher first.
    endpoints.sort(key=lambda ep: (-ep["z"], {"N": 0, "W": 1, "E": 2, "S": 3}[ep["side"]]))
    for index, ep in enumerate(endpoints):
        ep["label"] = "A" if index == 0 else "B"

    vmf = (
        "versioninfo\n{\n\t\"editorversion\" \"400\"\n\t\"formatversion\" \"100\"\n}\n"
        "visgroups\n{\n"
        '\tvisgroup\n\t{\n\t\t"name" "tmo_shell"\n\t\t"visgroupid" "1"\n\t\t"color" "80 180 220"\n\t}\n'
        '\tvisgroup\n\t{\n\t\t"name" "tmo_stub_A"\n\t\t"visgroupid" "2"\n\t\t"color" "220 80 80"\n\t}\n'
        '\tvisgroup\n\t{\n\t\t"name" "tmo_stub_B"\n\t\t"visgroupid" "3"\n\t\t"color" "220 140 80"\n\t}\n'
        '\tvisgroup\n\t{\n\t\t"name" "tmo_env"\n\t\t"visgroupid" "4"\n\t\t"color" "80 220 120"\n\t}\n'
        "}\n"
        'world\n{\n\t"id" "1"\n\t"classname" "worldspawn"\n\t"skyname" "sky_day01_01"\n'
        + "".join(solids)
        + "}\n"
        + "".join(entities)
    )
    (folder / f"{stem}_onboarded.vmf").write_text(vmf, encoding="utf-8")
    manifest = {
        "schema": "tmo-onboard-manifest/1",
        "project": "TMO",
        "author": "Metaladon",
        "module": stem,
        "slug": stem,
        "onboarded_vmf": str(folder / f"{stem}_onboarded.vmf"),
        "cell_size": 4080,
        "frame": {
            "frame_bbox": [0.0, 0.0, 0.0, 4080.0, 4080.0, ceiling],
            "nx": 1,
            "ny": 1,
            "cells": [{"ix": 0, "iy": 0}],
        },
        "endpoints": endpoints,
    }
    (folder / f"{stem}.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


class RouteSchemaTests(unittest.TestCase):
    def test_tree_schema_is_accepted_and_branch_assembly_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "route.json"
            path.write_text(
                json.dumps(
                    {
                        "schema": "tmo-assembly-route/1",
                        "start": {"cell": [1, 1], "heading": "E"},
                        "steps": [
                            {
                                "module": "wye",
                                "entry": "A",
                                "branches": [{"exit": "C", "steps": [{"module": "spur", "entry": "A"}]}],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            route = load_route(path)
            self.assertEqual(route.steps[0].branches[0].exit, "C")
            write_onboarded_cell(Path(tmp), "wye", ends="EW")
            write_onboarded_cell(Path(tmp), "spur", ends="W")
            with self.assertRaises(RouteError):
                assemble_route(path, onboarded_dir=tmp, output_dir=Path(tmp) / "out")


class SyntheticAssemblyTests(unittest.TestCase):
    def test_two_cells_mate_at_zero_and_seal_height_step(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            onboarded = root / "onboarded"
            onboarded.mkdir()
            write_onboarded_cell(onboarded, "westmod", ends="E", ceiling=512, east_z=32)
            write_onboarded_cell(onboarded, "eastmod", ends="W", ceiling=640, west_z=64)
            route = root / "route.json"
            route.write_text(
                json.dumps(
                    {
                        "schema": "tmo-assembly-route/1",
                        "start": {"cell": [2, 2], "heading": "E"},
                        "steps": [
                            {"module": "westmod", "entry": "A"},
                            {"module": "eastmod", "entry": "A"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out = root / "assembled"
            result = assemble_route(route, onboarded_dir=onboarded, output_dir=out)
            self.assertEqual(len(result["joints"]), 1)
            self.assertAlmostEqual(result["joints"][0]["distance"], 0.0, places=3)
            self.assertTrue(result["joints"][0]["normals_opposite"])
            self.assertEqual(result["modules"][0]["rot_z_deg"], 0)
            self.assertEqual(result["modules"][1]["rot_z_deg"], 0)
            self.assertTrue(result["mating"]["removed_walls"])
            kinds = {seal["kind"] for seal in result["mating"]["seals"]}
            self.assertIn("floor_step", kinds)
            self.assertIn("ceiling_step", kinds)
            self.assertEqual(result["validation"]["duplicate_id_count"], 0)
            self.assertEqual(result["errors"], [])
            self.assertFalse(result["validation"]["leaks"]["leak_risk"])
            self.assertEqual(result["kept_env_entities"].get("light_environment"), "westmod")
            nodes = parse_vmf_file(result["output_vmf"])
            lights = [
                node
                for node in nodes
                if node.name == "entity" and node.get("classname") == "light_environment"
            ]
            self.assertEqual(len(lights), 1)
            names = []
            for node in nodes:
                if node.name == "visgroups":
                    names = [child.get("name") for child in node.children]
            self.assertIn("01_westmod", names)
            self.assertIn("02_eastmod", names)
            self.assertTrue((out / "route.assembly.md").is_file())

    def test_cli_missing_root_fails_clearly(self) -> None:
        env = os.environ.pop("TMO_VMF_ROOT", None)
        onboarded = os.environ.pop("TMO_ONBOARDED_DIR", None)
        try:
            code = main(["missing.json"])
            self.assertEqual(code, 2)
        finally:
            if env is not None:
                os.environ["TMO_VMF_ROOT"] = env
            if onboarded is not None:
                os.environ["TMO_ONBOARDED_DIR"] = onboarded

    def test_gap_fill_reports_when_model_unset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            onboarded = root / "onboarded"
            onboarded.mkdir()
            write_onboarded_cell(onboarded, "gapa", ends="E", gap=8.0)
            write_onboarded_cell(onboarded, "gapb", ends="W", gap=8.0)
            route = root / "route.json"
            route.write_text(
                json.dumps(
                    {
                        "start": {"cell": [0, 0], "heading": 0},
                        "steps": [
                            {"module": "gapa", "entry": "A"},
                            {"module": "gapb", "entry": "A"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = assemble_route(route, onboarded_dir=onboarded, output_dir=root / "out")
            self.assertTrue(any("TODO" in note for note in result["mating"]["gap_fills"]))


def _find_onboarded(root: Path, token: str) -> Path | None:
    matches = sorted(root.rglob(f"*{token}*.manifest.json"))
    return matches[0] if matches else None


@unittest.skipUnless(resolve_vmf_root(), "TMO_VMF_ROOT is not set")
class RealModuleTests(unittest.TestCase):
    def test_onboarded_desertbus_manifest_is_readable(self) -> None:
        root = resolve_vmf_root()
        assert root is not None
        search_roots = [root, root / "onboarded", root / "tmodule" / "onboarded"]
        manifest = None
        onboarded = None
        for candidate in search_roots:
            if candidate.is_dir():
                manifest = _find_onboarded(candidate, "desertbus")
                if manifest is not None:
                    onboarded = candidate
                    break
        if manifest is None:
            self.skipTest("onboarded Desert Bus manifest not found under TMO_VMF_ROOT")
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "tmo-onboard-manifest/1")
        self.assertTrue(data["endpoints"])

        tokens = ("desertbus", "alpineclimb", "goldstone", "pfh", "platteharbor")
        found = {token: _find_onboarded(onboarded, token) for token in tokens}
        if any(path is None for path in found.values()):
            return
        with tempfile.TemporaryDirectory() as tmp:
            route = Path(tmp) / "route.json"
            route.write_text(
                json.dumps(
                    {
                        "schema": "tmo-assembly-route/1",
                        "start": {"cell": [4, 5], "heading": "S"},
                        "steps": [
                            {"module": "tmodule_metaladon_desertbus", "entry": "A"},
                            {"module": "tmodule_metaladon_alpineclimb_II", "entry": "A"},
                            {"module": "tmodule_metaladon_goldstone", "entry": "A"},
                            {"module": "tmodule_spdaylight_pfh", "entry": "A"},
                            {"module": "tmodule_metaladon_platteharbor_rehash", "entry": "A"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = assemble_route(route, onboarded_dir=onboarded, output_dir=Path(tmp) / "out")
            self.assertEqual(len(result["joints"]), 4)
            self.assertTrue(all(joint["distance"] == 0.0 for joint in result["joints"]))
            self.assertEqual(result["validation"]["duplicate_id_count"], 0)


if __name__ == "__main__":
    unittest.main()
