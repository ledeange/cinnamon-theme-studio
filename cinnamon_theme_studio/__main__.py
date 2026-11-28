from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _cmd_list() -> int:
    from . import discovery

    cinnamon = discovery.themes_with_component("cinnamon")
    gtk = discovery.themes_with_component("gtk-3.0")
    metacity = discovery.themes_with_component("metacity-1")
    icons = [i.name for i in discovery.scan_icon_themes()]
    cursors = [c.name for c in discovery.scan_cursor_themes()]

    def section(title: str, items: list[str]) -> None:
        print(f"== {title} ({len(items)}) ==")
        for name in items:
            print(f"  - {name}")
        print()

    section("Temi Cinnamon (pannello, menu, notifiche)", cinnamon)
    section("Temi GTK (controlli e applicazioni)", gtk)
    section("Bordi finestra (metacity)", metacity)
    section("Temi icone", icons)
    section("Temi cursore", cursors)
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    from . import storage
    from .spec import make_preset

    spec = make_preset(args.preset, name=args.name)
    if args.base:
        spec.base = args.base
    path = storage.write_theme(spec, root=Path(args.export))
    print(f"Tema «{spec.name}» generato in: {path}")
    print("Applicalo dalle Impostazioni dei temi di Cinnamon oppure con:")
    print(f"  gsettings set org.cinnamon.theme name '{spec.slug()}'")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cinnamon-theme-studio",
        description="Configuratore di temi per Linux Mint Cinnamon: colori, font, icone, pulsanti, bordi finestra e anteprima.",
    )
    parser.add_argument("--list", action="store_true", help="elenca i temi trovati ed esce (senza GUI)")
    parser.add_argument("--export", metavar="DIR", help="genera il tema nella cartella DIR senza aprire la GUI")
    parser.add_argument("--preset", choices=["chiaro", "scuro"], default="chiaro", help="preset di partenza per --export")
    parser.add_argument("--name", default="Il-Mio-Tema", help="nome del tema per --export")
    parser.add_argument("--base", default="", help="tema di base da cui ereditare (solo --export)")
    args = parser.parse_args(argv)

    if args.list:
        return _cmd_list()
    if args.export:
        return _cmd_export(args)

    from .app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
