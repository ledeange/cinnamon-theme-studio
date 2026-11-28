import tempfile
import unittest
from pathlib import Path

from cinnamon_theme_studio.discovery import (
    scan_cursor_themes,
    scan_icon_themes,
    scan_themes,
    themes_with_component,
)


def make_theme(base: Path, name: str, components: list[str], inherits: str = "") -> Path:
    d = base / name
    for comp in components:
        sub = d / comp
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "file.css").write_text("/* x */", encoding="utf-8")
    if inherits:
        (d / "index.theme").write_text(f"[Icon Theme]\nInherits={inherits}\n", encoding="utf-8")
    return d


class TestDiscovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.user = root / "home" / ".themes"
        self.sys = root / "usr" / "share" / "themes"
        self.icons = root / "usr" / "share" / "icons"
        make_theme(self.sys, "Mint-Y", ["cinnamon", "gtk-3.0", "metacity-1"], inherits="Mint-X")
        make_theme(self.sys, "Mint-X", ["gtk-3.0", "metacity-1"])
        make_theme(self.sys, "Solo-GTK", ["gtk-3.0"])
        make_theme(self.user, "Mint-Y", ["cinnamon"])
        make_theme(self.user, "Mio-Tema", ["cinnamon", "gtk-3.0", "metacity-1"])
        icon_dir = self.icons / "Mint-Y-Icons"
        (icon_dir / "48x48" / "apps").mkdir(parents=True)
        (icon_dir / "index.theme").write_text("[Icon Theme]\nName=Mint-Y-Icons\n", encoding="utf-8")
        cursor_dir = self.icons / "DMZ-White"
        (cursor_dir / "cursors").mkdir(parents=True)
        (cursor_dir / "index.theme").write_text("[Icon Theme]\nName=DMZ-White\n", encoding="utf-8")
        empty = self.icons / "Vuoto"
        empty.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_merges_same_name_across_dirs(self):
        themes = {t.name: t for t in scan_themes([self.user, self.sys])}
        self.assertIn("Mint-Y", themes)
        self.assertTrue(themes["Mint-Y"].has("cinnamon"))
        self.assertTrue(themes["Mint-Y"].has("metacity-1"))
        self.assertEqual(themes["Mint-Y"].inherits, "Mint-X")

    def test_user_dir_shadows_path(self):
        themes = {t.name: t for t in scan_themes([self.user, self.sys])}
        self.assertEqual(themes["Mint-Y"].path, self.user / "Mint-Y")

    def test_themes_with_component(self):
        names = themes_with_component("metacity-1", [self.user, self.sys])
        self.assertEqual(set(names), {"Mint-Y", "Mint-X", "Mio-Tema"})
        self.assertEqual(themes_with_component("cinnamon", [self.sys]), ["Mint-Y"])

    def test_scan_icons(self):
        icons = {i.name for i in scan_icon_themes([self.icons])}
        self.assertIn("Mint-Y-Icons", icons)
        self.assertIn("DMZ-White", icons)
        self.assertNotIn("Vuoto", icons)

    def test_scan_cursors(self):
        cursors = {i.name for i in scan_cursor_themes([self.icons])}
        self.assertEqual(cursors, {"DMZ-White"})

    def test_missing_dirs_are_ignored(self):
        self.assertEqual(scan_themes([Path("/non/esiste")]), [])
        self.assertEqual(scan_icon_themes([Path("/non/esiste")]), [])


if __name__ == "__main__":
    unittest.main()
