from __future__ import annotations

import configparser
import subprocess
from pathlib import Path
from typing import Callable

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
