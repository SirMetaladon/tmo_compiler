"""Machine paths for TMO onboarding.

TMO Project. Author: Metaladon.

Lookup order for each key, matching the Railmancer convention:

1. A CLI flag, when the caller passes one.
2. The environment variable named below, when it is set and not empty.
3. The same key in onboarding/settings.local.json, which is gitignored.
4. The default in this file.

There is no hard-coded machine path. If the VMF root is unset, callers
must fail with a message that says how to set it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

_DIR = Path(__file__).resolve().parent
LOCAL_PATH = _DIR / "settings.local.json"
EXAMPLE_PATH = _DIR / "settings.example.json"

DEFAULTS = {
    "vmf_root": "",
    "onboarded_dir": "",
    "gap_filler_model": "",
}

ENV = {
    "vmf_root": "TMO_VMF_ROOT",
    "onboarded_dir": "TMO_ONBOARDED_DIR",
    "gap_filler_model": "TMO_GAP_FILLER_MODEL",
}

MISSING_ROOT_MESSAGE = (
    "VMF root is not set. Pass a module path or --vmf-root, set TMO_VMF_ROOT, "
    "or copy onboarding/settings.example.json to onboarding/settings.local.json "
    "and set vmf_root. Originals stay in that folder; onboarded files are written "
    "to a sibling folder and never overwrite the inputs."
)


def _read_local(path: Path | None = None) -> dict:
    target = path or LOCAL_PATH
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def get(key: str, cli_value: str | None = None, local_path: Path | None = None) -> str:
    if cli_value not in (None, ""):
        return str(cli_value)
    env_name = ENV[key]
    override = os.environ.get(env_name)
    if override:
        return override
    local = _read_local(local_path).get(key)
    if local not in (None, ""):
        return str(local)
    return str(DEFAULTS[key])


def resolve_vmf_root(cli_value: str | None = None) -> Path | None:
    value = get("vmf_root", cli_value)
    if not value:
        return None
    return Path(value).expanduser()


def resolve_onboarded_dir(vmf_root: Path | None, cli_value: str | None = None) -> Path | None:
    value = get("onboarded_dir", cli_value)
    if value:
        return Path(value).expanduser()
    if vmf_root is None:
        return None
    # Sibling folder beside the originals, never inside them.
    # .../VMFs/tmodule -> .../VMFs/tmodule_onboarded
    return vmf_root.parent / f"{vmf_root.name}_onboarded"


def resolve_gap_filler_model(cli_value: str | None = None) -> str:
    return get("gap_filler_model", cli_value).strip()
