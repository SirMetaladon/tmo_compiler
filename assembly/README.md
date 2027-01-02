# TMO assembler

Author: Metaladon

This folder places onboarded TrackPack Modular modules onto the 8x8 cell grid and writes one assembled Hammer VMF. It depends on the onboarding package from PR 1. Original and onboarded module files stay outside this repository and are never overwritten.

## Paths

Shared keys reuse `onboarding/` lookup:

1. A CLI flag
2. An environment variable
3. `onboarding/settings.local.json` (gitignored)
4. Empty defaults

| Key | Environment variable | CLI flag | Meaning |
| --- | --- | --- | --- |
| `vmf_root` | `TMO_VMF_ROOT` | `--vmf-root` | Folder of original module VMFs |
| `onboarded_dir` | `TMO_ONBOARDED_DIR` | `--onboarded` | Folder of `<stem>_onboarded.vmf` and `<stem>.manifest.json` |
| `gap_filler_model` | `TMO_GAP_FILLER_MODEL` | `--gap-filler-model` | Same 8-unit filler model as onboarding |
| `assembled_dir` | `TMO_ASSEMBLED_DIR` | `--out` | Folder for assembled output |
| `vertical_clearance` | `TMO_VERTICAL_CLEARANCE` | `--clearance` | Clearance when two modules share a cell. Default 115 |

If `assembled_dir` is empty and the VMF root is `.../tmodule`, output goes to `.../tmodule/assembled/`.

There is no hard-coded machine path.

## Route file

AMC v4 will later write this JSON. Schema `tmo-assembly-route/1`:

```json
{
  "schema": "tmo-assembly-route/1",
  "start": {"cell": [4, 3], "heading": "S"},
  "steps": [
    {"module": "tmodule_metaladon_desertbus", "entry": "A"},
    {"module": "tmodule_metaladon_alpineclimb_II", "entry": "A"}
  ]
}
```

- `start.cell` is `[x, y]` on the 8x8 grid of 4080-unit cells. The first step's entry cell is placed on that grid cell.
- `start.heading` is the outward heading of that first entry (`E`/`N`/`W`/`S` or `0`/`90`/`180`/`270`).
- Each step names a module (stem, slug, or onboarded path) and the entry end id from its manifest (`A`, `B`, ...).
- The unused end becomes the exit. A staging module with one end uses that end as both entry and exit.
- A step may set `exit` and `branches` so a later wye can form a tree. Branch assembly is parsed and currently refused.

The 8x8 grid is centered on the Hammer origin: cell `(0, 0)` starts at `(-16320, -16320)`.

## Placement and joints

Modules rotate 0/90/180/270 only. Each exit meets the next entry in X/Y/Z using manifest endpoints. Onboarded floors sit at Z=0, so vertical offsets come from matching track height.

Two modules may not occupy the same cell unless one is entirely above the other by the configured clearance. The assembled map must stay within +/-16384.

At each joint the assembler:

1. Removes both modules' `tmo_shell` wall brushes on the shared face.
2. Adds `tools/toolsskybox` seals where floors, ceilings, or face spans differ.
3. Keeps one set of environment entities.
4. Logs paired `tmo_dtconn` ends. `--bridge-double-track` removes both split switches and inserts a straight. The default is off.
5. Fills exact 8-unit stub gaps when `gap_filler_model` is set, and reports the TODO when it is unset.
6. Prefixes entity names per module instance and nests visgroups under per-module parents.

## Output

- `<stem>.vmf` assembled map
- `<stem>.assembly.md` and `<stem>.assembly.json` reports: joints, errors, Source limits, leak-risk openings

## CLI

```bash
python -m assembly route.json --vmf-root /path/to/VMFs/tmodule --out /path/to/VMFs/tmodule/assembled
```

Python 3.10+ and the standard library only.

## Tests

```bash
python -m unittest discover -s assembly/tests -v
```

Synthetic tests build tiny onboarded modules in memory. Real-module tests run only when `TMO_VMF_ROOT` is set.
