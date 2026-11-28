from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path

from . import paths

THEME_COMPONENTS = ("cinnamon", "gtk-3.0", "gtk-2.0", "metacity-1", "xfwm4")


@dataclass
class ThemeInfo:
    name: str
    path: Path
    components: set[str] = field(default_factory=set)
    inherits: str = ""

    def has(self, component: str) -> bool:
        return component in self.components


@dataclass
class IconThemeInfo:
    name: str
    path: Path
    inherits: str = ""
    is_cursor: bool = False


def _read_inherits(theme_dir: Path) -> str:
    index = theme_dir / "index.theme"
    if not index.is_file():
        return ""
    parser = configparser.ConfigParser()
    try:
        parser.read(index, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        return ""
    for section in ("Icon Theme", "X-Theme"):
        if parser.has_section(section) and parser.has_option(section, "Inherits"):
            return parser.get(section, "Inherits").strip()
    return ""


def _detect_components(theme_dir: Path) -> set[str]:
    found: set[str] = set()
    for comp in THEME_COMPONENTS:
        comp_dir = theme_dir / comp
        if comp_dir.is_dir() and any(comp_dir.iterdir()):
            found.add(comp)
    if (theme_dir / "index.theme").is_file():
        found.add("index")
    return found


def scan_themes(theme_dirs: list[Path] | None = None) -> list[ThemeInfo]:
    dirs = [Path(d) for d in (theme_dirs if theme_dirs is not None else paths.theme_dirs())]
    merged: dict[str, ThemeInfo] = {}
    for base in dirs:
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            components = _detect_components(entry)
            if not components:
                continue
            inherits = _read_inherits(entry)
            if entry.name in merged:
                merged[entry.name].components |= components
                if not merged[entry.name].inherits:
                    merged[entry.name].inherits = inherits
            else:
                merged[entry.name] = ThemeInfo(entry.name, entry, components, inherits)
    return sorted(merged.values(), key=lambda t: t.name.lower())


def themes_with_component(component: str, theme_dirs: list[Path] | None = None) -> list[str]:
    return [t.name for t in scan_themes(theme_dirs) if t.has(component)]


def _scan_icon_like(dirs: list[Path], cursors_only: bool) -> list[IconThemeInfo]:
    out: list[IconThemeInfo] = []
    seen: set[str] = set()
    for base in dirs:
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            if not entry.is_dir() or entry.name.startswith(".") or entry.name == "default":
                continue
            is_cursor = (entry / "cursors").is_dir()
            if cursors_only and not is_cursor:
                continue
            has_icons = (entry / "index.theme").is_file() or any(
                sub.is_dir() for sub in entry.iterdir()
            )
            if not cursors_only and not has_icons and not is_cursor:
                continue
            if entry.name in seen:
                continue
            seen.add(entry.name)
            out.append(IconThemeInfo(entry.name, entry, _read_inherits(entry), is_cursor))
    return sorted(out, key=lambda t: t.name.lower())


def scan_icon_themes(icon_dirs: list[Path] | None = None) -> list[IconThemeInfo]:
    dirs = [Path(d) for d in (icon_dirs if icon_dirs is not None else paths.icon_dirs())]
    return _scan_icon_like(dirs, cursors_only=False)


def scan_cursor_themes(cursor_dirs: list[Path] | None = None) -> list[IconThemeInfo]:
    dirs = [Path(d) for d in (cursor_dirs if cursor_dirs is not None else paths.cursor_dirs())]
    return _scan_icon_like(dirs, cursors_only=True)
