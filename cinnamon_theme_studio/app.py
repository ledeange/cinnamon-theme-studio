from __future__ import annotations

import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, Gtk  # noqa: E402

from . import APP_ID, APP_NAME, applier, discovery, storage  # noqa: E402
from .editors import SpecEditor  # noqa: E402
from .preview import PreviewPane  # noqa: E402
from .spec import CUSTOM, ThemeSpec, make_preset  # noqa: E402


def show_message(parent: Gtk.Window, kind: Gtk.MessageType, title: str, text: str) -> None:
    dlg = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=kind,
        buttons=Gtk.ButtonsType.OK,
        text=title,
    )
    dlg.format_secondary_text(text)
    dlg.run()
    dlg.destroy()


class ThemeStudioApp(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window: Gtk.ApplicationWindow | None = None
        self.spec: ThemeSpec = storage.load_working_spec() or make_preset("chiaro")
        self.editor: SpecEditor | None = None
        self.preview: PreviewPane | None = None
        self.status: Gtk.Label | None = None
        self._css_page: Gtk.Widget | None = None

    def do_activate(self) -> None:
        win = Gtk.ApplicationWindow(
            application=self, title=APP_NAME, default_width=1220, default_height=800
        )
        self.window = win

        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.set_title(APP_NAME)
        header.set_subtitle("Configuratore di temi per Linux Mint Cinnamon")

        btn_reset = Gtk.Button(label="Ripristina")
        btn_reset.set_tooltip_text("Ricarica le impostazioni attuali del desktop")
        btn_reset.connect("clicked", self.on_reset)
        btn_undo = Gtk.Button(label="Annulla")
        btn_undo.set_tooltip_text("Ripristina le impostazioni del desktop salvate prima dell'ultimo Applica")
        btn_undo.connect("clicked", self.on_undo)
        btn_save = Gtk.Button(label="Salva tema")
        btn_save.set_tooltip_text("Salva il tema personalizzato in ~/.themes")
        btn_save.connect("clicked", self.on_save)
        btn_apply = Gtk.Button(label="Applica")
        btn_apply.get_style_context().add_class("suggested-action")
        btn_apply.set_tooltip_text("Applica il tema al desktop (gsettings)")
        btn_apply.connect("clicked", self.on_apply)
        header.pack_start(btn_reset)
        header.pack_start(btn_undo)
        header.pack_end(btn_apply)
        header.pack_end(btn_save)
        win.set_titlebar(header)

        cinnamon_themes = discovery.themes_with_component("cinnamon")
        gtk_themes = discovery.themes_with_component("gtk-3.0")
        metacity_themes = discovery.themes_with_component("metacity-1")
        icon_themes = [i.name for i in discovery.scan_icon_themes()]
        cursor_themes = [c.name for c in discovery.scan_cursor_themes()]

        self.editor = SpecEditor(self.spec, on_change=self.on_spec_changed)
        stack = Gtk.Stack()
        stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        stack.add_titled(
            self.editor.components_page(cinnamon_themes, gtk_themes, metacity_themes, icon_themes, cursor_themes),
            "componenti",
            "Componenti",
        )
        stack.add_titled(self.editor.colors_page(), "colori", "Colori")
        stack.add_titled(self.editor.fonts_page(), "font", "Font")
        stack.add_titled(self.editor.geometry_page(), "geometria", "Geometria")
        self._css_page = self.editor.css_page()
        stack.add_titled(self._css_page, "css", "File generati")

        sidebar = Gtk.StackSidebar()
        sidebar.set_stack(stack)
        left = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        left.pack_start(sidebar, False, False, 0)
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        left.pack_start(sep, False, False, 0)
        left.pack_start(stack, True, True, 0)

        self.preview = PreviewPane()
        right_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        right_header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.CENTER, margin=8)
        right_header = Gtk.Label(label="Anteprima in tempo reale:")
        right_header.get_style_context().add_class("dim-label")
        self.mode_combo = Gtk.ComboBoxText()
        self.mode_combo.append("custom", "tema personalizzato (base + modifiche)")
        self.mode_combo.append("base", "solo tema di base")
        self.mode_combo.set_active(0)
        self.mode_combo.connect("changed", lambda _c: self.refresh())
        right_header_box.pack_start(right_header, False, False, 0)
        right_header_box.pack_start(self.mode_combo, False, False, 0)
        right_box.pack_start(right_header_box, False, False, 0)
        right_box.pack_start(self.preview, True, True, 0)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_position(470)
        paned.pack1(left, True, False)
        paned.pack2(right_box, True, False)

        self.status = Gtk.Label(halign=Gtk.Align.START, margin=8, label="Pronto.")
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer.pack_start(paned, True, True, 0)
        outer.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)
        outer.pack_start(self.status, False, False, 0)
        win.add(outer)

        win.show_all()
        self.refresh()

    def _status(self, text: str) -> None:
        if self.status is not None:
            self.status.set_text(text)

    def refresh(self) -> None:
        try:
            storage.save_working_spec(self.spec)
        except OSError:
            pass
        components = self.editor.selected_components() if self.editor else self.spec.components
        if self.preview is not None:
            base_dir = storage.resolve_base_path(self.spec) if self.spec.base else None
            mode = self.mode_combo.get_active_id() if getattr(self, "mode_combo", None) else "custom"
            show_custom = mode != "base"
            if mode == "base" and not base_dir:
                self._status("Nessun tema di base selezionato: l'anteprima mostra il tema di sistema.")
            self.preview.update(
                self.spec,
                icon_theme=components.get("icons") or None,
                cursor_theme=components.get("cursor") or None,
                base_dir=base_dir,
                show_custom=show_custom,
            )
        if self.editor is not None:
            self.editor.refresh_css()
        self._check_font_installed()

    def _check_font_installed(self) -> None:
        try:
            from gi.repository import PangoCairo

            from .spec import parse_font_description

            font_map = PangoCairo.font_map_get_default()
            installed = {f.get_name().lower() for f in font_map.list_families()}
            family, _size, _weight, _style = parse_font_description(self.spec.font("interface"))
            if family.lower() not in installed:
                self._status(
                    f"Attenzione: il font «{family}» non è installato sul sistema; "
                    "verrà sostituito da un font di ripiego."
                )
        except Exception:
            pass

    def on_spec_changed(self) -> None:
        self.refresh()

    def on_save(self, _btn: Gtk.Button) -> None:
        errors = self.spec.validate()
        if errors:
            show_message(self.window, Gtk.MessageType.ERROR, "Impostazioni non valide", "\n".join(errors))
            return
        path = storage.write_theme(self.spec)
        msg = f"Tema «{self.spec.name}» salvato in:\n{path}"
        self._status(msg)
        show_message(self.window, Gtk.MessageType.INFO, "Tema salvato", msg)

    def on_apply(self, _btn: Gtk.Button) -> None:
        errors = self.spec.validate()
        if errors:
            show_message(self.window, Gtk.MessageType.ERROR, "Impostazioni non valide", "\n".join(errors))
            return
        try:
            applier.save_backup()
        except OSError as err:
            self._status(f"Avviso: backup non riuscito ({err}); applico comunque.")
        components = dict(self.editor.selected_components())
        custom_used = any(v == CUSTOM for v in components.values())
        if custom_used:
            path = storage.write_theme(self.spec)
            slug = self.spec.slug()
            components = {k: (slug if v == CUSTOM else v) for k, v in components.items()}
            self._status(f"Tema personalizzato salvato in {path} e applicato.")
        else:
            components = {k: v for k, v in components.items() if v}
            self._status("Applicazione dei temi selezionati…")
        ini_path = Path.home() / ".config" / "gtk-3.0" / "settings.ini"
        calls = applier.apply_components(
            components,
            font_name=self.spec.font("interface"),
            settings_ini=ini_path,
        )
        failed = [f"{schema} {key}" for schema, key, value, ok in calls if not ok]
        if failed:
            show_message(
                self.window,
                Gtk.MessageType.WARNING,
                "Alcune impostazioni non sono state applicate",
                "\n".join(failed),
            )
        else:
            summary = "\n".join(f"{key} → {value}" for _, key, value, _ in calls)
            show_message(self.window, Gtk.MessageType.INFO, "Tema applicato", summary)
        self.refresh()

    def on_undo(self, _btn: Gtk.Button) -> None:
        calls = applier.restore_backup()
        if not calls:
            self._status("Nessun backup da ripristinare.")
            show_message(self.window, Gtk.MessageType.INFO, "Niente da annullare", "Non c'è un backup salvato: usa Applica prima.")
            return
        failed = [f"{key}" for _, key, _, ok in calls if not ok]
        summary = "\n".join(f"{key} → {value}" for _, key, value, _ in calls)
        if failed:
            show_message(self.window, Gtk.MessageType.WARNING, "Ripristino parziale", "\n".join(failed))
        else:
            show_message(self.window, Gtk.MessageType.INFO, "Annullato", f"Impostazioni ripristinate:\n{summary}")
        self._status("Impostazioni del desktop ripristinate (Annulla).")
        self.refresh()

    def on_reset(self, _btn: Gtk.Button) -> None:
        current = applier.current_settings()
        self.spec = storage.load_working_spec() or make_preset("chiaro")
        for key in ("cinnamon", "gtk", "metacity", "icons", "cursor"):
            if key in current:
                self.spec.components[key] = current[key]
        if self.editor is not None:
            self.editor.spec = self.spec
        self._status("Impostazioni ricaricate dal desktop.")
        self.hold()
        try:
            if self.window is not None:
                self.window.destroy()
            self.do_activate()
        finally:
            self.release()


def run() -> int:
    app = ThemeStudioApp()
    return app.run(sys.argv)
