from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk, Pango  # noqa: E402

from .generator import build_theme_files  # noqa: E402
from .spec import (  # noqa: E402
    COLOR_ROLES,
    COMPONENT_ROLES,
    CUSTOM,
    FONT_ROLES,
    SIZE_ROLES,
    ThemeSpec,
    is_hex,
    normalize_hex,
)

CUSTOM_LABEL = "Personalizzato (generato da questa app)"
KEEP_LABEL = "Mantieni quello attuale"
NONE_LABEL = "(nessuno)"


def _rgba_from_hex(hex_color: str) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.parse(hex_color)
    return rgba


def _hex_from_rgba(rgba: Gdk.RGBA) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        round(rgba.red * 255), round(rgba.green * 255), round(rgba.blue * 255)
    )


class SpecEditor:
    def __init__(self, spec: ThemeSpec, on_change) -> None:
        self.spec = spec
        self.on_change = on_change
        self._updating = False
        self._component_combos: dict[str, tuple[Gtk.ComboBoxText, list[tuple[str, str]]]] = {}
        self._css_combo: Gtk.ComboBoxText | None = None
        self._css_view: Gtk.TextView | None = None

    def _emit(self, *args) -> None:
        if not self._updating:
            self.on_change()

    def selected_components(self) -> dict[str, str]:
        return dict(self.spec.components)

    def components_page(
        self,
        cinnamon_themes: list[str],
        gtk_themes: list[str],
        metacity_themes: list[str],
        icon_themes: list[str],
        cursor_themes: list[str],
    ) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=12, row_spacing=10, margin=16)
        row = 0

        grid.attach(Gtk.Label(label="Variante:", halign=Gtk.Align.END), 0, row, 1, 1)
        variant = Gtk.ComboBoxText()
        variant.append("chiaro", "Chiaro")
        variant.append("scuro", "Scuro")
        variant.set_active(1 if self.spec.dark else 0)
        variant.set_tooltip_text("Carica la palette chiara o scura (sovrascrive i colori attuali)")
        variant.connect("changed", self._on_variant)
        variant.set_hexpand(True)
        grid.attach(variant, 1, row, 1, 1)
        row += 1

        grid.attach(Gtk.Label(label="Nome del tema:", halign=Gtk.Align.END), 0, row, 1, 1)
        name_entry = Gtk.Entry(text=self.spec.name)
        name_entry.set_hexpand(True)
        name_entry.connect("changed", lambda e: (setattr(self.spec, "name", e.get_text()), self._emit()))
        grid.attach(name_entry, 1, row, 1, 1)
        row += 1

        grid.attach(Gtk.Label(label="Tema di base (eredita gli stili mancanti):", halign=Gtk.Align.END), 0, row, 1, 1)
        base_options = [("", NONE_LABEL)] + [(n, n) for n in cinnamon_themes]
        base_combo = Gtk.ComboBoxText()
        for value, label in base_options:
            base_combo.append(value, label)
        current_base = self.spec.base if self.spec.base in cinnamon_themes else ""
        base_combo.set_active(base_options.index((current_base, next(l for v, l in base_options if v == current_base))))
        base_combo.connect(
            "changed",
            lambda c: (setattr(self.spec, "base", c.get_active_id() or ""), self._emit()),
        )
        base_combo.set_hexpand(True)
        grid.attach(base_combo, 1, row, 1, 1)
        row += 1

        lists = {
            "cinnamon": cinnamon_themes,
            "gtk": gtk_themes,
            "metacity": metacity_themes,
            "icons": icon_themes,
            "cursor": cursor_themes,
        }
        for key, label in COMPONENT_ROLES:
            grid.attach(Gtk.Label(label=label + ":", halign=Gtk.Align.END), 0, row, 1, 1)
            allow_keep = key in ("icons", "cursor")
            options = [(CUSTOM, CUSTOM_LABEL)]
            if allow_keep:
                options.append(("", KEEP_LABEL))
            options += [(n, n) for n in lists[key]]
            combo = Gtk.ComboBoxText()
            for value, text in options:
                combo.append(value, text)
            current = self.spec.components.get(key, CUSTOM if not allow_keep else "")
            if current not in [v for v, _ in options]:
                options.append((current, current))
                combo.append(current, current)
            combo.set_active([v for v, _ in options].index(current))
            combo.connect(
                "changed",
                lambda c, k=key: self._set_component(k, c.get_active_id()),
            )
            combo.set_hexpand(True)
            grid.attach(combo, 1, row, 1, 1)
            self._component_combos[key] = (combo, options)
            row += 1
        return grid

    def _on_variant(self, combo: Gtk.ComboBoxText) -> None:
        kind = combo.get_active_id()
        if kind:
            self.spec.apply_variant(kind)
            self._emit()

    def _set_component(self, key: str, value: str | None) -> None:
        if value is not None:
            self.spec.components[key] = value
        self._emit()

    def colors_page(self) -> Gtk.Widget:
        self._color_widgets_map: dict[str, tuple[Gtk.Entry, Gtk.ColorButton]] = {}
        grid = Gtk.Grid(column_spacing=10, row_spacing=8, margin=16)
        for row, role in enumerate(COLOR_ROLES):
            grid.attach(Gtk.Label(label=role.label + ":", halign=Gtk.Align.END), 0, row, 1, 1)
            btn = Gtk.ColorButton(rgba=_rgba_from_hex(self.spec.color(role.key)))
            entry = Gtk.Entry(text=self.spec.color(role.key), width_chars=9)
            btn.connect("color-set", self._on_color_button, role.key)
            entry.connect("activate", self._on_hex_entry, role.key)
            grid.attach(btn, 1, row, 1, 1)
            grid.attach(entry, 2, row, 1, 1)
            self._color_widgets_map[role.key] = (entry, btn)
        return grid

    def _on_color_button(self, btn: Gtk.ColorButton, key: str) -> None:
        hex_color = _hex_from_rgba(btn.get_rgba())
        self.spec.colors[key] = hex_color
        entry, _ = self._color_widgets_map[key]
        self._updating = True
        try:
            entry.set_text(hex_color)
        finally:
            self._updating = False
        self.on_change()

    def _on_hex_entry(self, entry: Gtk.Entry, key: str) -> None:
        text = entry.get_text().strip()
        if is_hex(text):
            hex_color = normalize_hex(text)
            self.spec.colors[key] = hex_color
            _, btn = self._color_widgets_map[key]
            btn.set_rgba(_rgba_from_hex(hex_color))
            entry.get_style_context().remove_class("error")
            self.on_change()
        else:
            entry.set_text(self.spec.color(key))
            entry.get_style_context().add_class("error")

    def fonts_page(self) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=12, row_spacing=10, margin=16)
        for row, (key, label) in enumerate(FONT_ROLES):
            grid.attach(Gtk.Label(label=label + ":", halign=Gtk.Align.END), 0, row, 1, 1)
            btn = Gtk.FontButton(font_name=self.spec.font(key))
            btn.connect("font-set", self._on_font, key)
            btn.set_hexpand(True)
            grid.attach(btn, 1, row, 1, 1)
        return grid

    def _on_font(self, btn: Gtk.FontButton, key: str) -> None:
        self.spec.fonts[key] = btn.get_font_name()
        self._emit()

    def geometry_page(self) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=12, row_spacing=10, margin=16)
        for row, role in enumerate(SIZE_ROLES):
            grid.attach(Gtk.Label(label=role.label + ":", halign=Gtk.Align.END), 0, row, 1, 1)
            scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, role.minimum, role.maximum, 1)
            scale.set_value(self.spec.size(role.key))
            scale.set_hexpand(True)
            scale.set_digits(0)
            spin = Gtk.SpinButton.new_with_range(role.minimum, role.maximum, 1)
            spin.set_value(self.spec.size(role.key))
            scale.connect("value-changed", self._on_size_scale, role.key, spin)
            spin.connect("value-changed", self._on_size_spin, role.key, scale)
            grid.attach(scale, 1, row, 1, 1)
            grid.attach(spin, 2, row, 1, 1)
        return grid

    def _on_size_scale(self, scale: Gtk.Scale, key: str, spin: Gtk.SpinButton) -> None:
        value = int(scale.get_value())
        self._updating = True
        try:
            spin.set_value(value)
        finally:
            self._updating = False
        self.spec.sizes[key] = value
        self._emit()

    def _on_size_spin(self, spin: Gtk.SpinButton, key: str, scale: Gtk.Scale) -> None:
        if self._updating:
            return
        value = int(spin.get_value())
        self._updating = True
        try:
            scale.set_value(value)
        finally:
            self._updating = False
        self.spec.sizes[key] = value
        self._emit()

    def css_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        files = sorted(build_theme_files(self.spec).keys())
        combo = Gtk.ComboBoxText()
        for name in files:
            combo.append(name, name)
        combo.set_active(0)
        combo.connect("changed", lambda c: self.refresh_css())
        box.pack_start(combo, False, False, 0)
        view = Gtk.TextView()
        view.set_editable(False)
        view.set_monospace(True)
        view.override_font(Pango.FontDescription("Monospace 9"))
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(view)
        box.pack_start(scrolled, True, True, 0)
        self._css_combo = combo
        self._css_view = view
        self.refresh_css()
        return box

    def refresh_css(self) -> None:
        if self._css_combo is None or self._css_view is None:
            return
        name = self._css_combo.get_active_id()
        files = build_theme_files(self.spec)
        text = files.get(name, next(iter(files.values())))
        self._css_view.get_buffer().set_text(text)
