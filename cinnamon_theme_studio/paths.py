from __future__ import annotations

import os
from pathlib import Path


def xdg_data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def xdg_data_dirs() -> list[Path]:
    raw = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share")
    return [Path(p) for p in raw.split(":") if p]


def _dedupe(dirs: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    out: list[Path] = []
    for d in dirs:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


def theme_dirs() -> list[Path]:
    dirs = [xdg_data_home() / "themes", Path.home() / ".themes"]
    dirs += [d / "themes" for d in xdg_data_dirs()]
    return _dedupe(dirs)


def icon_dirs() -> list[Path]:
    dirs = [Path.home() / ".icons", xdg_data_home() / "icons"]
    dirs += [d / "icons" for d in xdg_data_dirs()]
    dirs.append(Path("/usr/share/pixmaps"))
    return _dedupe(dirs)


def cursor_dirs() -> list[Path]:
    return icon_dirs()


def user_themes_dir() -> Path:
    return Path.home() / ".themes"


def config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "cinnamon-theme-studio"
