from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .generator import generate_preview_css, generate_shell_css  # noqa: E402
from .spec import COLOR_ROLES, ThemeSpec  # noqa: E402

PREVIEW_ICONS = (
    "folder",
    "document-open",
    "document-new",
    "user-trash",
    "emblem-favorite",
    "system-shutdown",
)


class PreviewPane(Gtk.Box):
    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.provider = Gtk.CssProvider()
        self.base_provider = Gtk.CssProvider()
        self.error_label = Gtk.Label(halign=Gtk.Align.CENTER, margin=6)
        self.error_label.get_style_context().add_class("pv-error")
        self.error_label.hide()
        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.root.get_style_context().add_class("cts-pv-root")
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, self.base_provider, Gtk.STYLE_PROVIDER_PRIORITY_THEME + 10
            )
            Gtk.StyleContext.add_provider_for_screen(
                screen, self.provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 10
            )
        self._icon_images: list[tuple[Gtk.Image, str]] = []
        self._swatches: dict[str, Gtk.Widget] = {}
        self._build()
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(self.root)
        self.pack_start(self.error_label, False, False, 0)
        self.pack_start(scrolled, True, True, 0)

    def _box(self, style_class: str, orientation=Gtk.Orientation.HORIZONTAL, spacing=6) -> Gtk.Box:
        box = Gtk.Box(orientation=orientation, spacing=spacing)
        box.get_style_context().add_class(style_class)
        return box

    def _spacer(self) -> Gtk.Widget:
        box = Gtk.Box()
        box.set_hexpand(True)
        return box

    def _icon(self, name: str, pixel_size: int = 16) -> Gtk.Image:
        img = Gtk.Image.new_from_icon_name(name, Gtk.IconSize.LARGE_TOOLBAR)
        img.set_pixel_size(pixel_size)
        self._icon_images.append((img, name))
        return img

    def _build(self) -> None:
        panel = self._box("pv-panel")
        menu_btn = Gtk.Button(label="☰ Menu")
        menu_btn.get_style_context().add_class("pv-pbtn")
        apps_btn = Gtk.Button(label="Applicazioni")
        apps_btn.get_style_context().add_class("pv-pbtn")
        applet = self._box("pv-applet")
        applet.pack_start(Gtk.Label(label="12:00"), False, False, 0)
        panel.pack_start(menu_btn, False, False, 0)
        panel.pack_start(apps_btn, False, False, 0)
        panel.pack_start(self._spacer(), True, True, 0)
        panel.pack_start(applet, False, False, 0)
        self.root.pack_start(panel, False, False, 0)

        menu = self._box("pv-menu", orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for icon, label, hover in (
            ("document-new", "Nuovo documento", False),
            ("document-open", "Apri…", False),
            ("user-trash", "Elimina", True),
            ("help-browser", "Preferenze", False),
        ):
            row = self._box("pv-menu-item", spacing=8)
            if hover:
                row.get_style_context().add_class("demo-hover")
            row.pack_start(self._icon(icon), False, False, 0)
            row.pack_start(Gtk.Label(label=label, halign=Gtk.Align.START), False, False, 0)
            menu.pack_start(row, False, False, 0)
        self.root.pack_start(menu, False, False, 0)

        window = self._box("pv-window", orientation=Gtk.Orientation.VERTICAL, spacing=0)
        titlebar = self._box("pv-titlebar", spacing=6)
        title = Gtk.Label(label="Documento senza titolo — Editor di testo")
        title.get_style_context().add_class("pv-title")
        title.set_halign(Gtk.Align.START)
        title.set_hexpand(True)
        titlebar.pack_start(title, True, True, 0)
        for label, is_close in (("–", False), ("▢", False), ("✕", True)):
            btn = Gtk.Button(label=label)
            btn.get_style_context().add_class("pv-wbtn")
            if is_close:
                btn.get_style_context().add_class("close")
            titlebar.pack_start(btn, False, False, 0)
        window.pack_start(titlebar, False, False, 0)

        content = self._box("pv-content", orientation=Gtk.Orientation.VERTICAL, spacing=12)
        heading = Gtk.Label(label="Controlli GTK", halign=Gtk.Align.START)
        heading.get_style_context().add_class("pv-title")
        content.pack_start(heading, False, False, 0)

        fonts_row = self._box("pv-fonts", spacing=16)
        doc_label = Gtk.Label(label="Documento: AaBbCc 0123", halign=Gtk.Align.START)
        doc_label.get_style_context().add_class("pv-font-doc")
        mono_label = Gtk.Label(label="Monospace: AaBbCc 0123", halign=Gtk.Align.START)
        mono_label.get_style_context().add_class("pv-font-mono")
        fonts_row.pack_start(doc_label, False, False, 0)
        fonts_row.pack_start(mono_label, False, False, 0)
        content.pack_start(fonts_row, False, False, 0)

        buttons = self._box("pv-buttons", spacing=6)
        normal = Gtk.Button(label="Normale")
        hover = Gtk.Button(label="In evidenza")
        hover.get_style_context().add_class("demo-hover")
        active = Gtk.Button(label="Premuto")
        active.get_style_context().add_class("demo-active")
        disabled = Gtk.Button(label="Disabilitato")
        disabled.set_sensitive(False)
        suggested = Gtk.Button(label="Azione suggerita")
        suggested.get_style_context().add_class("suggested-action")
        destructive = Gtk.Button(label="Elimina")
        destructive.get_style_context().add_class("destructive-action")
        for b in (normal, hover, active, disabled, suggested, destructive):
            buttons.pack_start(b, False, False, 0)
        content.pack_start(buttons, False, False, 0)

        entry = Gtk.Entry()
        entry.set_text("Testo di esempio")
        entry.set_hexpand(True)
        content.pack_start(entry, False, False, 0)

        sel_label = Gtk.Label(label="Selezione (riga selezionata):", halign=Gtk.Align.START)
        content.pack_start(sel_label, False, False, 0)
        store = Gtk.ListStore(str)
        for name in ("Home", "Documenti", "Scaricati"):
            store.append((name,))
        tree = Gtk.TreeView(model=store)
        tree.set_headers_visible(False)
        tree.append_column(Gtk.TreeViewColumn("Nome", Gtk.CellRendererText(), text=0))
        tree.get_selection().select_path(Gtk.TreePath.new_from_string("0"))
        content.pack_start(tree, False, False, 0)

        toggles = self._box("pv-toggles", spacing=12)
        check = Gtk.CheckButton.new_with_label("Opzione attiva")
        check.set_active(True)
        radio_a = Gtk.RadioButton.new_with_label(None, "Scelta A")
        radio_a.set_active(True)
        radio_b = Gtk.RadioButton.new_with_label_from_widget(radio_a, "Scelta B")
        switch = Gtk.Switch()
        switch.set_active(True)
        switch_label = Gtk.Label(label="Interruttore")
        for w in (check, radio_a, radio_b, switch, switch_label):
            toggles.pack_start(w, False, False, 0)
        content.pack_start(toggles, False, False, 0)

        progress = Gtk.ProgressBar()
        progress.set_fraction(0.65)
        content.pack_start(progress, False, False, 0)

        scale = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 0, 100, 1
        )
        scale.set_value(30)
        scale.set_hexpand(True)
        content.pack_start(scale, False, False, 0)

        scrollbar = Gtk.Scrollbar.new(
            Gtk.Orientation.HORIZONTAL,
            Gtk.Adjustment(value=20, lower=0, upper=100, step_increment=1, page_increment=10, page_size=10),
        )
        content.pack_start(scrollbar, False, False, 0)

        icons_label = Gtk.Label(label="Icone del tema selezionato:", halign=Gtk.Align.START)
        content.pack_start(icons_label, False, False, 0)
        icons_row = self._box("pv-icons", spacing=10)
        for name in PREVIEW_ICONS:
            icons_row.pack_start(self._icon(name, 24), False, False, 0)
        content.pack_start(icons_row, False, False, 0)

        palette_label = Gtk.Label(label="Palette dei colori:", halign=Gtk.Align.START)
        content.pack_start(palette_label, False, False, 0)
        grid = Gtk.Grid(column_spacing=6, row_spacing=6)
        for index, role in enumerate(COLOR_ROLES):
            swatch = self._box(f"pv-sw-{role.key}")
            swatch.get_style_context().add_class("pv-swatch")
            swatch.set_tooltip_text(f"{role.label} — {role.key}")
            self._swatches[role.key] = swatch
            grid.attach(swatch, index % 6, index // 6, 1, 1)
        content.pack_start(grid, False, False, 0)

        window.pack_start(content, False, False, 0)
        self.root.pack_start(window, False, False, 0)

    def _load_base_css(self, base_dir: str | None) -> None:
        try:
            base_css = Path(base_dir) / "gtk-3.0" / "gtk.css" if base_dir else None
            if base_css is not None and base_css.is_file():
                self.base_provider.load_from_path(str(base_css))
            else:
                self.base_provider.load_from_data(b"")
        except Exception:
            try:
                self.base_provider.load_from_data(b"")
            except Exception:
                pass

    def update(
        self,
        spec: ThemeSpec,
        icon_theme: str | None = None,
        cursor_theme: str | None = None,
        base_dir: str | None = None,
        show_custom: bool = True,
    ) -> None:
        try:
            self._load_base_css(base_dir)
            if show_custom:
                css = generate_preview_css(spec)
            else:
                css = generate_shell_css()
            self.provider.load_from_data(css.encode("utf-8"))
            self.error_label.hide()
        except GLib.Error as err:
            self.error_label.set_text(f"Errore nel CSS generato: {err.message}")
            self.error_label.show()
        except Exception as err:
            self.error_label.set_text(f"Errore nell'anteprima: {err}")
            self.error_label.show()
        try:
            settings = Gtk.Settings.get_default()
            if settings is not None:
                if icon_theme:
                    settings.set_property("gtk-icon-theme-name", icon_theme)
                if cursor_theme:
                    settings.set_property("gtk-cursor-theme-name", cursor_theme)
                settings.set_property("gtk-font-name", spec.font("interface"))
            size = spec.size("icon_size")
            for img, name in self._icon_images:
                img.set_from_icon_name(name, Gtk.IconSize.LARGE_TOOLBAR)
                img.set_pixel_size(size if name in PREVIEW_ICONS else 16)
            for key, swatch in self._swatches.items():
                role = next(r for r in COLOR_ROLES if r.key == key)
                swatch.set_tooltip_text(f"{role.label}: {spec.color(key)}")
        except Exception as err:
            self.error_label.set_text(f"Errore nell'anteprima: {err}")
            self.error_label.show()
