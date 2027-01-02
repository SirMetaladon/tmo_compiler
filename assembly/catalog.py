"""Locate onboarded modules and their manifests.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from onboarding.inventory import module_slug
from onboarding.vmf_ast import parse_vmf_file

from .constants import MANIFEST_SCHEMA
from .route import RouteError


@dataclass
class Endpoint:
    label: str
    pos: tuple[float, float, float]
    heading: str
    outward: tuple[int, int]
    side: str
    cell: tuple[int, int]
    z: float
    double_track: bool
    internal_gap: float | None
    origin: tuple[float, float, float] | None
    yaw: float | None


@dataclass
class OnboardedModule:
    name: str
    slug: str
    vmf_path: Path
    manifest_path: Path
    manifest: dict
    nodes: list
    endpoints: dict[str, Endpoint]
    cells: list[tuple[int, int]]
    frame_bbox: tuple[float, float, float, float, float, float]
    nx: int
    ny: int


def _as_xyz(value) -> tuple[float, float, float]:
    return (float(value[0]), float(value[1]), float(value[2]))


def _endpoint_from_manifest(raw: dict) -> Endpoint:
    cell = raw.get("cell") or [0, 0]
    outward = raw.get("outward") or [0, 0]
    heading = raw.get("heading") or raw.get("side") or ""
    origin = raw.get("origin")
    return Endpoint(
        label=str(raw["label"]),
        pos=_as_xyz(raw["pos"]),
        heading=str(heading),
        outward=(int(outward[0]), int(outward[1])),
        side=str(raw.get("side") or heading),
        cell=(int(cell[0]), int(cell[1])),
        z=float(raw.get("z", raw["pos"][2])),
        double_track=bool(raw.get("double_track")),
        internal_gap=None if raw.get("internal_gap") is None else float(raw["internal_gap"]),
        origin=None if origin is None else _as_xyz(origin),
        yaw=None if raw.get("yaw") is None else float(raw["yaw"]),
    )


def load_manifest(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    schema = data.get("schema")
    if schema != MANIFEST_SCHEMA:
        raise RouteError(f"{path} has schema {schema!r}; expected {MANIFEST_SCHEMA}")
    return data


def _candidate_stems(token: str) -> list[str]:
    path = Path(token)
    stem = path.stem
    if stem.endswith("_onboarded"):
        stem = stem[: -len("_onboarded")]
    names = [stem, path.name, token]
    slug = module_slug(stem)
    if slug not in names:
        names.append(slug)
    return names


def resolve_module_paths(token: str, onboarded_dir: Path | None) -> tuple[Path, Path]:
    raw = Path(token).expanduser()
    search: list[Path] = []
    if raw.exists():
        search.append(raw)
    if onboarded_dir is not None:
        search.append(onboarded_dir)

    def from_vmf(vmf: Path) -> tuple[Path, Path] | None:
        if not vmf.is_file():
            return None
        stem = vmf.stem[: -len("_onboarded")] if vmf.stem.endswith("_onboarded") else vmf.stem
        manifest = vmf.with_name(f"{stem}.manifest.json")
        if manifest.is_file():
            return vmf, manifest
        return None

    def from_manifest(manifest: Path) -> tuple[Path, Path] | None:
        if not manifest.is_file():
            return None
        data = json.loads(manifest.read_text(encoding="utf-8"))
        vmf = Path(data.get("onboarded_vmf") or "")
        if not vmf.is_file():
            stem = manifest.name[: -len(".manifest.json")]
            vmf = manifest.with_name(f"{stem}_onboarded.vmf")
        if vmf.is_file():
            return vmf, manifest
        return None

    if raw.is_file():
        if raw.suffix.lower() == ".vmf":
            found = from_vmf(raw)
            if found:
                return found
        if raw.name.endswith(".manifest.json"):
            found = from_manifest(raw)
            if found:
                return found

    roots = []
    if onboarded_dir is not None:
        roots.append(onboarded_dir)
    if raw.is_dir():
        roots.append(raw)

    stems = _candidate_stems(token)
    for root in roots:
        if not root.is_dir():
            continue
        for stem in stems:
            direct = [
                root / f"{stem}_onboarded.vmf",
                root / f"{stem}.manifest.json",
            ]
            found = from_vmf(direct[0]) or from_manifest(direct[1])
            if found:
                return found
        # Nested onboarded folders keep the original subfolder layout.
        for stem in stems:
            matches = sorted(root.rglob(f"{stem}.manifest.json")) + sorted(
                root.rglob(f"{stem}_onboarded.vmf")
            )
            for match in matches:
                found = from_manifest(match) if match.name.endswith(".manifest.json") else from_vmf(match)
                if found:
                    return found
        slug = module_slug(Path(token).stem)
        for manifest in sorted(root.rglob("*.manifest.json")):
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if data.get("slug") == slug or data.get("module") == Path(token).stem:
                found = from_manifest(manifest)
                if found:
                    return found

    raise RouteError(
        f"onboarded module not found for {token!r}. Expected <stem>_onboarded.vmf and "
        f"<stem>.manifest.json under {onboarded_dir or 'the onboarded folder'}."
    )


def load_module(token: str, onboarded_dir: Path | None) -> OnboardedModule:
    vmf_path, manifest_path = resolve_module_paths(token, onboarded_dir)
    manifest = load_manifest(manifest_path)
    frame = manifest.get("frame") or {}
    cells = [(int(c["ix"]), int(c["iy"])) for c in frame.get("cells") or []]
    bbox = frame.get("frame_bbox") or [0, 0, 0, 4080, 4080, 0]
    endpoints = {
        ep.label: ep
        for ep in (_endpoint_from_manifest(raw) for raw in manifest.get("endpoints") or [])
    }
    if not endpoints:
        raise RouteError(f"{manifest_path} has no endpoints")
    return OnboardedModule(
        name=str(manifest.get("module") or vmf_path.stem),
        slug=str(manifest.get("slug") or module_slug(vmf_path.stem)),
        vmf_path=vmf_path,
        manifest_path=manifest_path,
        manifest=manifest,
        nodes=parse_vmf_file(vmf_path),
        endpoints=endpoints,
        cells=cells,
        frame_bbox=(
            float(bbox[0]),
            float(bbox[1]),
            float(bbox[2]),
            float(bbox[3]),
            float(bbox[4]),
            float(bbox[5]),
        ),
        nx=int(frame.get("nx") or 1),
        ny=int(frame.get("ny") or 1),
    )
