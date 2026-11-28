from __future__ import annotations

import configparser
import json
import os
import subprocess
from pathlib import Path
from typing import Callable

from . import paths

SCHEMAS: dict[str, tuple[str, str]] = {
    "cinnamon": ("org.cinnamon.theme", "name"),
    "gtk": ("org.cinnamon.desktop.interface", "gtk-theme"),
    "icons": ("org.cinnamon.desktop.interface", "icon-theme"),
    "cursor": ("org.cinnamon.desktop.interface", "cursor-theme"),
    "metacity": ("org.cinnamon.desktop.wm.preferences", "theme"),
    "font": ("org.cinnamon.desktop.interface", "font-name"),
}


def default_set(schema: str, key: str, value: str) -> bool:
    try:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        Gio.Settings.new(schema).set_string(key, value)
        return True
    except Exception:
        result = subprocess.run(
            ["gsettings", "set", schema, key, value],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0


def default_get(schema: str, key: str) -> str | None:
    try:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        return Gio.Settings.new(schema).get_string(key)
    except Exception:
        result = subprocess.run(
            ["gsettings", "get", schema, key],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return None
        return result.stdout.strip().strip("'").strip('"')


def current_settings(get_fn: Callable[[str, str], str | None] | None = None) -> dict[str, str]:
    get = get_fn or default_get
    out: dict[str, str] = {}
    for comp, (schema, key) in SCHEMAS.items():
        value = get(schema, key)
        if value:
            out[comp] = value
    return out


def apply_components(
    components: dict[str, str],
    font_name: str | None = None,
    settings_ini: Path | None = None,
    set_fn: Callable[[str, str, str], bool] | None = None,
) -> list[tuple[str, str, str, bool]]:
    set_value = set_fn or default_set
    calls: list[tuple[str, str, str, bool]] = []
    for comp in ("cinnamon", "gtk", "metacity", "icons", "cursor"):
        value = components.get(comp, "")
        if not value:
            continue
        schema, key = SCHEMAS[comp]
        ok = bool(set_value(schema, key, value))
        calls.append((schema, key, value, ok))
    if font_name:
        schema, key = SCHEMAS["font"]
        ok = bool(set_value(schema, key, font_name))
        calls.append((schema, key, font_name, ok))
    if settings_ini is not None:
        write_gtk_settings_ini(
            settings_ini,
            gtk_theme=components.get("gtk", ""),
            icon_theme=components.get("icons", ""),
            cursor_theme=components.get("cursor", ""),
            font_name=font_name or "",
        )
    return calls


def gtk_settings_ini_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config_home) / "gtk-3.0" / "settings.ini"


def backup_file() -> Path:
    return paths.config_dir() / "gsettings-backup.json"


def save_backup(get_fn: Callable[[str, str], str | None] | None = None, ini_path: Path | None = None, dest: Path | None = None) -> Path:
    ini = Path(ini_path) if ini_path is not None else gtk_settings_ini_path()
    data = {
        "values": current_settings(get_fn),
        "settings_ini": ini.read_text(encoding="utf-8") if ini.is_file() else None,
    }
    out = Path(dest) if dest is not None else backup_file()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def load_backup(path: Path | None = None) -> dict | None:
    p = Path(path) if path is not None else backup_file()
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def restore_backup(set_fn: Callable[[str, str, str], bool] | None = None, ini_path: Path | None = None, path: Path | None = None) -> list[tuple[str, str, str, bool]]:
    data = load_backup(path)
    if not data:
        return []
    values = dict(data.get("values") or {})
    font_name = values.get("font") or None
    calls = apply_components(values, font_name=font_name, settings_ini=None, set_fn=set_fn)
    ini = Path(ini_path) if ini_path is not None else gtk_settings_ini_path()
    ini_text = data.get("settings_ini")
    if ini_text is not None:
        ini.parent.mkdir(parents=True, exist_ok=True)
        ini.write_text(ini_text, encoding="utf-8")
    return calls


def write_gtk_settings_ini(
    path: Path,
    gtk_theme: str,
    icon_theme: str,
    cursor_theme: str,
    font_name: str,
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    parser = configparser.ConfigParser()
    if path.is_file():
        try:
            parser.read(path, encoding="utf-8")
        except (configparser.Error, UnicodeDecodeError):
            parser = configparser.ConfigParser()
    if not parser.has_section("Settings"):
        parser.add_section("Settings")
    if gtk_theme:
        parser.set("Settings", "gtk-theme-name", gtk_theme)
    if icon_theme:
        parser.set("Settings", "gtk-icon-theme-name", icon_theme)
    if cursor_theme:
        parser.set("Settings", "gtk-cursor-theme-name", cursor_theme)
    if font_name:
        parser.set("Settings", "gtk-font-name", font_name)
    with path.open("w", encoding="utf-8") as fh:
        parser.write(fh)
