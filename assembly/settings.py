"""Machine paths and assembly options.

TMO Project. Author: Metaladon.

Shared keys reuse the onboarding lookup: CLI flag, then environment variable,
then gitignored settings.local.json, then empty defaults. Assembly-only keys
use the same order, reading assembly/settings.local.json first and then
onboarding/settings.local.json.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from onboarding.settings import (
    resolve_gap_filler_model,
    resolve_onboarded_dir,
    resolve_vmf_root,
)
from onboarding.settings import LOCAL_PATH as ONBOARDING_LOCAL_PATH

from .constants import DEFAULT_VERTICAL_CLEARANCE

_DIR = Path(__file__).resolve().parent
LOCAL_PATH = _DIR / "settings.local.json"
EXAMPLE_PATH = _DIR / "settings.example.json"

DEFAULTS = {
    "assembled_dir": "",
    "vertical_clearance": str(DEFAULT_VERTICAL_CLEARANCE),
}

ENV = {
    "assembled_dir": "TMO_ASSEMBLED_DIR",
    "vertical_clearance": "TMO_VERTICAL_CLEARANCE",
}

MISSING_ROOT_MESSAGE = (
    "VMF root is not set. Pass --vmf-root, set TMO_VMF_ROOT, or copy "
    "onboarding/settings.example.json to onboarding/settings.local.json and set "
    "vmf_root. Onboarded modules are read from <VMF root>/onboarded/ unless "
    "TMO_ONBOARDED_DIR or --onboarded is set."
)


def _read_json(path: Path) -> dict:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def get(key: str, cli_value: str | None = None) -> str:
    if cli_value not in (None, ""):
        return str(cli_value)
    env_name = ENV[key]
    override = os.environ.get(env_name)
    if override:
        return override
    local = _read_json(LOCAL_PATH).get(key)
    if local not in (None, ""):
        return str(local)
    shared = _read_json(ONBOARDING_LOCAL_PATH).get(key)
    if shared not in (None, ""):
        return str(shared)
    return str(DEFAULTS[key])


def resolve_assembled_dir(
    vmf_root: Path | None,
    onboarded_dir: Path | None,
    cli_value: str | None = None,
) -> Path | None:
    value = get("assembled_dir", cli_value)
    if value:
        return Path(value).expanduser()
    if vmf_root is not None:
        return vmf_root / "assembled"
    if onboarded_dir is not None:
        return onboarded_dir.parent / "assembled"
    return None


def resolve_vertical_clearance(cli_value: str | float | None = None) -> float:
    raw = get("vertical_clearance", None if cli_value is None else str(cli_value))
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"vertical clearance must be a number, got {raw!r}") from exc
    if value < 0:
        raise ValueError("vertical clearance must be >= 0")
    return value


__all__ = [
    "MISSING_ROOT_MESSAGE",
    "resolve_assembled_dir",
    "resolve_gap_filler_model",
    "resolve_onboarded_dir",
    "resolve_vertical_clearance",
    "resolve_vmf_root",
]
