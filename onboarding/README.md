# TMO module onboarding

Author: Metaladon

This folder is the intake system for the **TMO Project**. TMO means **TrackPack Modular**: a modular Garry's Mod train-map standard in the same family as Free-Mo or T-Trak. Contributors author each module as a Hammer / Hammer++ VMF inside a standard skybox cell.

Original module files are data, not code. They stay outside this repository. Onboarding reads them from a local VMF root and writes a separate onboarded copy, manifest, and report. It never overwrites an input.

The classifier is deterministic, rule-based Python. If a rule cannot classify something confidently, the report flags it for human review.

## Paths

Machine paths are separate from the onboarding rules. Each key is looked up in this order:

1. A CLI flag
2. An environment variable
3. `onboarding/settings.local.json` (gitignored)
4. The empty defaults in `onboarding/settings.py`

Copy `onboarding/settings.example.json` to `onboarding/settings.local.json` and fill in the local folders.

| Key | Environment variable | CLI flag | Meaning |
| --- | --- | --- | --- |
| `vmf_root` | `TMO_VMF_ROOT` | `--vmf-root` | Folder of original module VMFs, including subfolders |
| `onboarded_dir` | `TMO_ONBOARDED_DIR` | `--out` | Folder for onboarded output |
| `gap_filler_model` | `TMO_GAP_FILLER_MODEL` | `--gap-filler-model` | Model used to fill exact 8-unit stub gaps |

There is no hard-coded machine path. If neither an input path nor a VMF root is set, the command stops and says how to set one.

If `onboarded_dir` is empty and the VMF root is `.../VMFs/tmodule`, output goes to `.../VMFs/tmodule/onboarded/`. That folder belongs to the bot. Subfolder layout is preserved. Output names are:

- `<stem>_onboarded.vmf`
- `<stem>.manifest.json`
- `<stem>.report.md`

Each run overwrites that module's previous onboarded files. The originals stay untouched and can be run again. The scanner skips the `onboarded/` folder so those copies are not treated as new inputs.

The tool refuses to write onboarded files into the same folder as the original module files.

## Module standard

- Cells are 4080 x 4080 Hammer units. A module occupies one or more cells.
- The full stitched map is an 8x8 grid: `8 * 4080 = 32640`.
- Each module is enclosed by 16-unit `tools/toolsskybox` walls and a skybox ceiling, with a nodraw floor.
- Mainline endpoints sit at the center of a cell edge. The usual stub is `s0064_0fw_0pg_+0064x00000x0000.mdl`.
- Endpoint midpoint = `origin - 32 * forward(yaw)`.
- A module may have any number of ends: one for staging, two for a through route, three for a wye, and so on.
- Double-track ends use a split switch whose model name contains `m0fw_0fw_0fw_minr2048`.
- Modules may rotate 0 / 90 / 180 / 270 degrees. Mirroring is not allowed.

## Canonical origin

Onboarded copies are translated so the snapped frame minimum is at `X = 0`, `Y = 0` and the bottom of the shell floor is at `Z = 0`. Endpoint heights in the manifest are relative to that datum.

## Pipeline

1. Parse the VMF losslessly.
2. Classify shell, stubs, double-track connectors, temporary geometry, environment entities, movers, and content.
3. Fit the 4080 frame and audit endpoints.
4. Build a directed track graph and test pairwise end-to-end travel.
5. With `--fix`, apply safe repairs to the onboarded copy only.
6. Annotate `tmo_*` visgroups and write the manifest and report.
7. Re-parse the written VMF and run QC again.

## Fixes

Applied only with `--fix`:

- Unhide classified shell brushes and end stubs.
- Move environment entities into a hidden group.
- Prefix generic entity names with `tmo_<module>_`.
- Fill exact 8-unit stub gaps when `gap_filler_model` is set.
- Translate the module onto the canonical origin and floor datum.

Not changed automatically:

- Geometry outside the box, including temporary blocks. Those are reported only.
- Off-center endpoints.
- Gaps larger than 8 units, such as 80-unit gaps.
- Moving, teleport, and path systems. Desert Bus highway cars are intentional and stay in place.

The 8-unit filler will be BlackIce's 8-unit track piece, packed with the map. Its model path is still a config value. Until `gap_filler_model` is set, 8-unit gaps are listed as a TODO and left unfilled.

## Reachability

A module is valid only when every entrance has a direct path to every other entrance. A train must be able to travel between any two ends without stopping and backing up, respecting switch direction. Plain track is bidirectional. A switch allows travel between the points and either leg, but not from one heel to the other.

Each pair is reported as `PASS`, `FAIL`, or `UNKNOWN`. A single-end module is `N/A`.

## Visgroups

| Visgroup | Meaning |
| --- | --- |
| `tmo_shell` | Skybox walls, ceiling, and nodraw floor |
| `tmo_stub_A`, `tmo_stub_B`, ... | Mainline end stubs. A is the higher endpoint; equal elevations order N, W, E, S |
| `tmo_dtconn_A`, `tmo_dtconn_B`, ... | Double-track split switch near that endpoint |
| `tmo_temp` | Temporary or measure geometry identified during classification |
| `tmo_env` | Per-module environment entities |
| `tmo_content` | Remaining module content |

## Manifest

Each module writes `<stem>.manifest.json` with schema `tmo-onboard-manifest/1`. Important fields include the frame, endpoints with relative `z`, original offsets, fixes, QC findings, and `reachability.pairs`.

Each manifest also records provenance for a tracking sheet:

- `source`: source file path
- `source_mtime`: source modified time, UTC
- `source_sha256`: source file hash
- `tool_version` and `tool_commit`
- `onboarded_at`: UTC time of the run

## CLI

```bash
python -m onboarding --vmf-root /path/to/VMFs/tmodule --fix --report
python -m onboarding /path/to/VMFs/tmodule/module.vmf --out /path/to/VMFs/tmodule/onboarded --fix --report
```

Python 3.10+ and the standard library only.

## Tests

```bash
python -m unittest discover -s onboarding/tests -v
```

The suite keeps synthetic unit tests that build tiny VMF text in the test code. Real-module tests read from `TMO_VMF_ROOT` and are skipped when that folder is not set. The repository contains no VMF files.

## How to add a QC check

1. Open `onboarding/qc.py`.
2. Write a function that accepts `QCContext` and returns a list of `QCFinding`.
3. Decorate it with `@check("your_check_name")`.

`run_checks` picks up every decorated function.
