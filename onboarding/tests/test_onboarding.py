"""Onboarding tests against real TMO module fixtures.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from onboarding.pipeline import analyze_nodes, onboard_vmf
from onboarding.vmf_ast import parse_vmf_file

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DESERT = FIXTURES / "tmodule_metaladon_desertbus.vmf"
GOLD = FIXTURES / "tmodule_metaladon_goldstone.vmf"
PFH = FIXTURES / "tmodule_spdaylight_pfh.vmf"
NEWBURG = FIXTURES / "tmodule_metaladon_newburg_II.vmf"
ALPINE = FIXTURES / "tmodule_metaladon_alpineclimb_II.vmf"
PLATTE = FIXTURES / "tmodule_metaladon_platteharbor_rehash.vmf"


def analyze(path: Path) -> dict:
    return analyze_nodes(parse_vmf_file(path), path.stem, after_fix=False)


def qc_messages(analysis: dict, check: str) -> list[str]:
    return [f.message for f in analysis["findings"] if f.check == check]


class FixtureFactTests(unittest.TestCase):
    def test_desertbus_shell_4084_and_endpoint_16_off(self) -> None:
        analysis = analyze(DESERT)
        shell = analysis["frame"].shell_size
        self.assertIsNotNone(shell)
        self.assertAlmostEqual(shell[1], 4084.0, places=2)
        offsets = [ep.along_edge_offset for ep in analysis["endpoints"]]
        self.assertTrue(any(off is not None and abs(off - 16.0) < 0.1 for off in offsets))
        self.assertTrue(any("4084" in msg for msg in qc_messages(analysis, "shell_multiple_of_4080")))
        self.assertTrue(any("16.000u off the cell-edge center" in msg for msg in qc_messages(analysis, "endpoint_centered")))

    def test_goldstone_hidden_ceiling_and_8u_gaps(self) -> None:
        analysis = analyze(GOLD)
        self.assertTrue(qc_messages(analysis, "visible_ceiling_coverage"))
        gaps = [ep.internal_gap for ep in analysis["endpoints"]]
        self.assertEqual(len(gaps), 2)
        for gap in gaps:
            self.assertIsNotNone(gap)
            self.assertAlmostEqual(gap, 8.0, places=2)

    def test_pfh_temp_blocks_and_double_track(self) -> None:
        analysis = analyze(PFH)
        temp = qc_messages(analysis, "temporary_blocks")
        self.assertGreaterEqual(len(temp), 2)
        self.assertTrue(all("1048" in msg for msg in temp))
        self.assertEqual(len(analysis["endpoints"]), 2)
        self.assertTrue(all(ep.double_track for ep in analysis["endpoints"]))

    def test_newburg_two_endpoints_in_endstubs(self) -> None:
        analysis = analyze(NEWBURG)
        self.assertEqual(len(analysis["endpoints"]), 2)
        for ep in analysis["endpoints"]:
            self.assertIn("endstubs", [v.lower() for v in ep.visgroups])
            self.assertEqual(ep.source, "visgroup")

    def test_alpine_shell_oversize_and_hidden_stubs(self) -> None:
        analysis = analyze(ALPINE)
        shell = analysis["frame"].shell_size
        self.assertAlmostEqual(shell[0], 4096.0, places=2)
        self.assertAlmostEqual(shell[1], 8176.0, places=2)
        self.assertTrue(all(ep.hidden for ep in analysis["endpoints"]))
        south = next(ep for ep in analysis["endpoints"] if ep.side == "S")
        self.assertIsNotNone(south.internal_gap)
        self.assertGreaterEqual(south.internal_gap, 80.0)


class FixRoundTripTests(unittest.TestCase):
    def _onboard(self, path: Path) -> tuple[dict, dict]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        result = onboard_vmf(path, tmp.name, apply_fix=True, write_report=True)
        written = analyze_nodes(parse_vmf_file(result["onboarded_vmf"]), path.stem, after_fix=True)
        return result, written

    def test_desertbus_fix_seals_shell_but_keeps_center_offset_flagged(self) -> None:
        result, written = self._onboard(DESERT)
        self.assertAlmostEqual(written["frame"].shell_size[1], 4080.0, places=2)
        self.assertFalse(any(f.check == "shell_multiple_of_4080" for f in written["findings"]))
        self.assertTrue(any(ep.along_edge_offset == 16.0 for ep in written["endpoints"]))
        self.assertTrue(all(not ep.hidden for ep in written["endpoints"]))
        self.assertTrue(result["needs_review"])

    def test_goldstone_fix_unhides_ceiling_and_stubs(self) -> None:
        _, written = self._onboard(GOLD)
        self.assertFalse(any(f.check == "visible_ceiling_coverage" for f in written["findings"]))
        self.assertTrue(all(not ep.hidden for ep in written["endpoints"]))
        self.assertTrue(all(ep.internal_gap == 8.0 for ep in written["endpoints"]))
        self.assertAlmostEqual(written["frame"].shell_size[0], 12240.0, places=2)
        self.assertAlmostEqual(written["frame"].shell_size[1], 16320.0, places=2)

    def test_pfh_fix_removes_temp_blocks(self) -> None:
        result, written = self._onboard(PFH)
        self.assertFalse(any(f.check == "temporary_blocks" for f in written["findings"]))
        self.assertTrue(all(ep.double_track for ep in written["endpoints"]))
        manifest = json.loads(Path(result["manifest"]).read_text(encoding="utf-8"))
        self.assertTrue(any("removed temporary block" in fix for fix in manifest["fixes"]))
        nodes = parse_vmf_file(result["onboarded_vmf"])
        names = []
        def walk(ns):
            for n in ns:
                if n.name.lower() == "visgroup":
                    names.append(n.get("name"))
                walk(n.children)
        for n in nodes:
            if n.name.lower() == "visgroups":
                walk(n.children)
        for required in ("tmo_shell", "tmo_stub_A", "tmo_stub_B", "tmo_temp", "tmo_env", "tmo_content"):
            self.assertIn(required, names)

    def test_newburg_fix_keeps_endstub_endpoints(self) -> None:
        _, written = self._onboard(NEWBURG)
        self.assertEqual(len(written["endpoints"]), 2)
        self.assertTrue(all(not ep.hidden for ep in written["endpoints"]))
        self.assertAlmostEqual(written["frame"].snapped_min[0], 0.0, places=2)
        self.assertAlmostEqual(written["frame"].snapped_min[1], 0.0, places=2)


if __name__ == "__main__":
    unittest.main()
