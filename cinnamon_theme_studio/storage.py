from __future__ import annotations

import json
from pathlib import Path

from . import discovery, paths
from .generator import build_theme_files
from .spec import ThemeSpec

SPEC_FILE = "cts-spec.json"


def user_themes_dir() -> Path:
    return paths.user_themes_dir()


def theme_dir_for(spec: ThemeSpec, root: Path | None = None) -> Path:
    base = Path(root) if root is not None else user_themes_dir()
    return base / spec.slug()


def resolve_base_path(spec: ThemeSpec) -> str | None:
    if not spec.base:
        return None
    for theme in discovery.scan_themes():
        if theme.name == spec.base:
            return str(theme.path)
    return None


def write_theme(spec: ThemeSpec, root: Path | None = None) -> Path:
    target = theme_dir_for(spec, root)
    base_path = resolve_base_path(spec)
    base_rel: str | None = None
    if base_path and spec.base and Path(base_path).parent == target.parent:
        base_rel = spec.base
        base_path = None
    files = build_theme_files(spec, base_path=base_path, base_rel=base_rel)
    for rel, content in files.items():
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    (target / SPEC_FILE).write_text(spec.to_json(), encoding="utf-8")
    return target


def load_spec(theme_dir: Path) -> ThemeSpec | None:
    return ThemeSpec.load(Path(theme_dir) / SPEC_FILE)


def list_user_themes(root: Path | None = None) -> list[Path]:
    base = Path(root) if root is not None else user_themes_dir()
    if not base.is_dir():
        return []
    return sorted((d for d in base.iterdir() if d.is_dir() and not d.name.startswith(".")), key=lambda p: p.name.lower())


def working_spec_path() -> Path:
    return paths.config_dir() / "working-spec.json"


def save_working_spec(spec: ThemeSpec) -> None:
    spec.save(working_spec_path())


def load_working_spec() -> ThemeSpec | None:
    return ThemeSpec.load(working_spec_path())


def export_spec_json(spec: ThemeSpec) -> str:
    return json.dumps(spec.to_dict(), ensure_ascii=False, indent=2)
