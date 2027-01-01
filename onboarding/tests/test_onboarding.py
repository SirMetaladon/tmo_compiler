"""Small synthetic tests for TMO onboarding.

TMO Project. Author: Metaladon.

These tests build tiny VMF text in memory. They do not load real modules.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from onboarding.cli import main
from onboarding.pipeline import analyze_nodes, onboard_vmf
from onboarding.settings import MISSING_ROOT_MESSAGE, get
from onboarding.vmf_ast import parse_vmf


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


def _box(solid_id: int, x0, y0, z0, x1, y1, z1, material: str) -> str:
    planes = [
        f"({x0} {y1} {z1}) ({x1} {y1} {z1}) ({x1} {y0} {z1})",
        f"({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0})",
        f"({x0} {y1} {z1}) ({x0} {y0} {z1}) ({x0} {y0} {z0})",
        f"({x1} {y1} {z0}) ({x1} {y0} {z0}) ({x1} {y0} {z1})",
        f"({x1} {y1} {z1}) ({x0} {y1} {z1}) ({x0} {y1} {z0})",
        f"({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y0} {z0})",
    ]
    sides = "".join(_side(solid_id * 10 + i, plane, material) for i, plane in enumerate(planes, start=1))
    return f"solid\n{{\n\t\"id\" \"{solid_id}\"\n{sides}}}\n"


def _entity(eid: int, classname: str, origin: str, extra: str = "") -> str:
    return (
        "entity\n{\n"
        f'\t"id" "{eid}"\n'
        f'\t"classname" "{classname}"\n'
        f'\t"origin" "{origin}"\n'
        f"{extra}"
        '\teditor\n\t{\n\t\t"visgroupshown" "1"\n\t\t"visgroupautoshown" "1"\n\t}\n'
        "}\n"
    )


def synthetic_module(*, gap: float = 0.0, second_end: bool = True, mover: bool = False) -> str:
    """One 4080 cell centered on the origin, floor bottom at Z = 48."""
    solids = [
        _box(1, -2040, -2040, 48, 2040, 2040, 64, "tools/toolsnodraw"),
        _box(2, -2040, -2040, 1888, 2040, 2040, 1904, "tools/toolsskybox"),
        _box(3, -2040, -2040, 64, -2024, 2040, 1888, "tools/toolsskybox"),
        _box(4, 2024, -2040, 64, 2040, 2040, 1888, "tools/toolsskybox"),
        _box(5, -2040, -2040, 64, 2040, -2024, 1888, "tools/toolsskybox"),
        _box(6, -2040, 2024, 64, 2040, 2040, 1888, "tools/toolsskybox"),
    ]
    # West stub: yaw 180, origin 32u outside the west face. Inner end at x=-2008.
    # East stub similarly. A straight fills the middle, leaving `gap` at the west end.
    west_inner = -2008.0
    east_inner = 2008.0
    track_origin = west_inner + gap
    track_length = int(east_inner - track_origin) if second_end else 1024
    entities = [
        _entity(
            10,
            "prop_static",
            "-2072 0 80",
            '\t"model" "models/trakpak3_rsg/straights/s0064_0fw_0pg_+0064x00000x0000.mdl"\n'
            '\t"angles" "0 180 0"\n',
        ),
        _entity(
            11,
            "prop_static",
            f"{track_origin} 0 80",
            f'\t"model" "models/trakpak3_rsg/straights/s{track_length:04d}_0fw_0pg_+{track_length:04d}x00000x0000.mdl"\n'
            '\t"angles" "0 0 0"\n',
        ),
    ]
    if second_end:
        entities.append(
            _entity(
                12,
                "prop_static",
                "2072 0 80",
                '\t"model" "models/trakpak3_rsg/straights/s0064_0fw_0pg_+0064x00000x0000.mdl"\n'
                '\t"angles" "0 0 0"\n',
            )
        )
    if mover:
        entities.append(
            _entity(
                20,
                "func_tracktrain",
                "0 0 2000",
                '\t"targetname" "sky_car"\n',
            )
        )
        entities.append(
            _entity(
                21,
                "prop_dynamic",
                "0 0 2000",
                '\t"parentname" "sky_car"\n'
                '\t"model" "models/props_vehicles/van.mdl"\n',
            )
        )
    return (
        "versioninfo\n{\n\t\"editorversion\" \"400\"\n\t\"formatversion\" \"100\"\n}\n"
        "visgroups\n{\n}\n"
        "world\n{\n\t\"id\" \"1\"\n\t\"classname\" \"worldspawn\"\n"
        + "".join(solids)
        + "}\n"
        + "".join(entities)
    )


class SettingsTests(unittest.TestCase):
    def test_missing_root_fails_clearly(self) -> None:
        env = os.environ.pop("TMO_VMF_ROOT", None)
        try:
            self.assertEqual(get("vmf_root"), "")
            code = main([])
            self.assertEqual(code, 2)
        finally:
            if env is not None:
                os.environ["TMO_VMF_ROOT"] = env
        self.assertIn("TMO_VMF_ROOT", MISSING_ROOT_MESSAGE)


class SyntheticModuleTests(unittest.TestCase):
    def test_fix_sets_floor_datum_and_keeps_relative_endpoint_z(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "cell.vmf"
            source.write_text(synthetic_module(), encoding="utf-8")
            out = Path(tmp) / "out"
            result = onboard_vmf(source, out, apply_fix=True, write_report=False)
            written = analyze_nodes(parse_vmf(Path(result["onboarded_vmf"]).read_text(encoding="utf-8")), "cell", True)
            self.assertAlmostEqual(written["frame"].snapped_min[0], 0.0, places=2)
            self.assertAlmostEqual(written["frame"].snapped_min[1], 0.0, places=2)
            self.assertAlmostEqual(written["frame"].floor_bbox[2], 0.0, places=2)
            heights = sorted(ep.midpoint[2] for ep in written["endpoints"])
            self.assertEqual(heights, [32.0, 32.0])
            self.assertTrue(Path(result["onboarded_vmf"]).name.endswith("_onboarded.vmf"))
            self.assertTrue(source.exists())

    def test_eight_unit_gap_fills_only_when_model_is_configured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "gap.vmf"
            source.write_text(synthetic_module(gap=8.0), encoding="utf-8")
            bare = onboard_vmf(source, Path(tmp) / "bare", apply_fix=True, write_report=False)
            self.assertTrue(any("TODO" in fix and "8" in fix for fix in bare["fixes"]))
            filled = onboard_vmf(
                source,
                Path(tmp) / "filled",
                apply_fix=True,
                write_report=False,
                gap_filler_model="models/trakpak3_rsg/straights/s0008_0fw_0pg_+0008x00000x0000.mdl",
            )
            self.assertTrue(any("filled" in fix for fix in filled["fixes"]))
            written = analyze_nodes(
                parse_vmf(Path(filled["onboarded_vmf"]).read_text(encoding="utf-8")),
                "gap",
                True,
            )
            west = min(written["endpoints"], key=lambda ep: ep.midpoint[0])
            self.assertIsNotNone(west.internal_gap)
            self.assertLessEqual(west.internal_gap, 1.0)

    def test_large_gap_is_not_filled(self) -> None:
        analysis = analyze_nodes(parse_vmf(synthetic_module(gap=80.0)), "gap", False)
        self.assertTrue(any(ep.internal_gap == 80.0 for ep in analysis["endpoints"]))
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "wide.vmf"
            source.write_text(synthetic_module(gap=80.0), encoding="utf-8")
            result = onboard_vmf(
                source,
                Path(tmp) / "out",
                apply_fix=True,
                write_report=False,
                gap_filler_model="models/example/s0008.mdl",
            )
            self.assertFalse(any(fix.startswith("filled") for fix in result["fixes"]))
            self.assertTrue(any(f["check"] == "endpoint_gap" for f in result["qc"]))

    def test_reachability_and_single_end(self) -> None:
        two = analyze_nodes(parse_vmf(synthetic_module()), "cell", False)
        self.assertEqual(two["reachability"].status, "PASS")
        one = analyze_nodes(parse_vmf(synthetic_module(second_end=False)), "staging", False)
        self.assertEqual(one["reachability"].status, "N/A")

    def test_movers_are_informational(self) -> None:
        analysis = analyze_nodes(parse_vmf(synthetic_module(mover=True)), "cell", False)
        mover_findings = [f for f in analysis["findings"] if f.check in ("intentional_movers", "content_above_ceiling")]
        self.assertTrue(any(f.check == "intentional_movers" and f.severity == "info" for f in mover_findings))
        above = [f for f in analysis["findings"] if f.check == "content_above_ceiling"]
        self.assertTrue(above)
        self.assertTrue(all(f.severity == "info" for f in above))


if __name__ == "__main__":
    unittest.main()
