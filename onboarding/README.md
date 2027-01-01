# TMO module onboarding

Author: Metaladon

This folder is the intake system for the **TMO Project**. TMO means **TrackPack Modular**: a modular Garry's Mod train-map standard in the same family as Free-Mo or T-Trak. Contributors author each module as a Hammer / Hammer++ VMF inside a standard skybox cell. Those original files stay untouched.

Onboarding writes a separate **onboarded** VMF for each module: a bot-edited, annotated copy that later TMO tools can trust. The stitcher that chains modules along an AMC route should read the sidecar manifest, not guess from the raw contributor file.

The classifier is deterministic, rule-based Python. If a rule cannot classify something confidently, the report flags it for human review.

## Module standard

- Cells are 4080 x 4080 Hammer units. A module occupies one or more cells (3x1, 2x2, L-shapes, and so on).
- The full stitched map is an 8x8 grid: `8 * 4080 = 32640`, inside Source's +/-16384 world.
- Each module is enclosed by 16-unit `tools/toolsskybox` walls and a skybox ceiling, with a nodraw floor. Some files hide that shell.
- Mainline endpoints sit at the center of a cell edge. The usual stub is the short TrakPak3 straight `models/trakpak3_rsg/straights/s0064_0fw_0pg_+0064x00000x0000.mdl`.
- Endpoint midpoint = `origin - 32 * forward(yaw)`.
- Authors have grouped stubs in visgroups named `ends`, `endstubs`, `endtrack`, `end`, and similar. Some hide the stubs.
- Double-track ends use a split switch whose model name contains `m0fw_0fw_0fw_minr2048`.
- Modules may rotate 0 / 90 / 180 / 270 degrees. Mirroring is not allowed.
- Authored origins vary: centered on the world origin, starting at 0, or sitting at negative Z.

The snapped cell frame is derived from 4080-sized floor and ceiling slabs when they exist. The raw skybox bounds are kept separately so an oversized shell can be reported.

## Canonical origin

Onboarded copies are translated so the snapped frame's minimum X and minimum Y sit at `0, 0`. Z is left unchanged, because module floors are authored at different elevations.

## Pipeline

1. **Parse** the VMF losslessly: hidden objects, visgroups, duplicate keys, displacements, and Hammer++ face vertices.
2. **Classify** shell walls, ceilings, floors, end stubs, double-track connectors, temporary blocks, environment entities, and content. Classification uses texture, geometry, and position.
3. **Grid fit** the module from the shell and cell slabs, snap to 4080 multiples, and record occupied cells plus endpoint sides.
4. **Stub audit** checks centering, boundary plane, gap to internal track, visibility, and double-track connectors.
5. **Fix** only the onboarded copy, and only where the repair is safe. Every repair is logged.
6. **Annotate** standard `tmo_*` visgroups and write a sidecar JSON manifest.
7. **Report** a per-module Markdown file and a batch summary.
8. **Re-parse** the written VMF and run QC again so the manifest describes the file downstream tools will actually read.

## Safe fixes

Applied only with `--fix`:

- Unhide classified shell brushes and end stubs.
- Hide skybox extras that stick outside the snapped 4080 frame (4-unit fakecaps, 16-unit seal walls, and similar).
- Remove temporary extension blocks that use an end/jig/measure convention and stick outside the cell.
- Move environment entities into a hidden group.
- Prefix generic entity names with `tmo_<module>_`.
- Translate the module to the canonical origin.

Not auto-fixed, because moving authored rail can break the module:

- Endpoints that are off the cell-edge center.
- Gaps between a stub and internal track.
- Content that sits outside the box or above the ceiling, unless it matches the temporary-block rule.

Those stay in the report for Metaladon to review.

## Visgroups written into the onboarded VMF

| Visgroup | Meaning |
| --- | --- |
| `tmo_shell` | Skybox walls, ceiling, and nodraw floor |
| `tmo_stub_A` / `tmo_stub_B` | Mainline end stubs. A is the higher endpoint; equal elevations order N, W, E, S |
| `tmo_dtconn_A` / `tmo_dtconn_B` | Double-track split switch near that endpoint |
| `tmo_temp` | Temporary or measure geometry identified during classification |
| `tmo_env` | Per-module environment entities |
| `tmo_content` | Remaining module content |

Original author visgroups are preserved. The `tmo_*` groups are added beside them.

## Manifest schema

Each module writes `<slug>.manifest.json` with schema `tmo-onboard-manifest/1`.

Important fields:

- `cell_size`: 4080
- `canonical_origin`: `min_corner_xy_0`
- `frame.cells`: occupied cell indices after the snap
- `frame.shell_size`: skybox span used by QC
- `endpoints[]`: `label`, `pos`, `heading`, `z`, `side`, `cell`, `double_track`, `internal_gap`, `along_edge_offset`, `hidden`
- `offsets`: shell multiple error and original endpoint offsets
- `fixes`: logged repairs
- `qc`: findings with `check`, `severity` (`error`, `warning`, `review`), and `message`
- `needs_review`: true when any error or review finding remains

The stitcher and AMC should consume this manifest.

## CLI

From the repository root:

```bash
python -m onboarding path/to/module.vmf --out onboarding/output --report
python -m onboarding path/to/modules --out onboarding/output --fix --report
```

`--fix` writes the repaired onboarded copy. Without `--fix`, onboarding still classifies, annotates, and reports.

Python 3.10+ and the standard library only.

## Tests

```bash
python -m unittest discover -s onboarding/tests -v
```

Fixtures live in `onboarding/tests/fixtures/`.

## How to add a QC check

1. Open `onboarding/qc.py`.
2. Write a function that accepts `QCContext` and returns a list of `QCFinding`.
3. Decorate it with `@check("your_check_name")`.

```python
@check("example_check")
def check_example(ctx: QCContext) -> list[QCFinding]:
    if not ctx.endpoints:
        return [QCFinding("example_check", "review", "no endpoints to inspect")]
    return []
```

`run_checks` picks up every decorated function. A problem found in one module should become a check every module must pass.

## Package layout

- `vmf_ast.py` — lossless VMF parser and serializer
- `placement.py` — transform and name-prefix helpers
- `inventory.py` — solids, entities, bounds, visgroups
- `classify.py` — rule-based roles
- `grid.py` — 4080 frame and cell footprint
- `stubs.py` — endpoint audit
- `qc.py` — check registry
- `fix.py` — safe repairs
- `annotate.py` — `tmo_*` visgroups
- `pipeline.py` / `cli.py` — orchestration and command line
