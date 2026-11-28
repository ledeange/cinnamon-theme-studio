import configparser
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cinnamon_theme_studio import applier, storage
from cinnamon_theme_studio.discovery import ThemeInfo
from cinnamon_theme_studio.spec import ThemeSpec, make_preset


class TestStorage(unittest.TestCase):
    def test_write_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_preset("scuro", name="Tema Prova")
            target = storage.write_theme(spec, root=root)
            self.assertEqual(target, root / "tema-prova")
            self.assertTrue((target / "cinnamon" / "cinnamon.css").is_file())
            self.assertTrue((target / "gtk-3.0" / "gtk.css").is_file())
            self.assertTrue((target / "metacity-1" / "metacity-theme-3.xml").is_file())
            self.assertTrue((target / "metacity-1" / "metacity-theme-1.xml").is_file())
            self.assertTrue((target / "index.theme").is_file())
            loaded = storage.load_spec(target)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.to_dict(), spec.to_dict())

    def test_write_theme_resolves_base_to_absolute_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_preset("chiaro", name="Tema Con Base")
            spec.base = "Mint-Y"
            fake = [ThemeInfo("Mint-Y", Path("/usr/share/themes/Mint-Y"), {"cinnamon", "gtk-3.0"})]
            with mock.patch.object(storage.discovery, "scan_themes", return_value=fake):
                target = storage.write_theme(spec, root=root)
            css = (target / "cinnamon" / "cinnamon.css").read_text(encoding="utf-8")
            gtk = (target / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
            self.assertIn('@import url("file:///usr/share/themes/Mint-Y/cinnamon/cinnamon.css");', css)
            self.assertIn('@import url("file:///usr/share/themes/Mint-Y/gtk-3.0/gtk.css");', gtk)

    def test_write_theme_base_sibling_uses_relative_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_dir = root / "Mint-Y"
            base_dir.mkdir()
            spec = make_preset("chiaro", name="Tema Vicino")
            spec.base = "Mint-Y"
            fake = [ThemeInfo("Mint-Y", base_dir, {"gtk-3.0"})]
            with mock.patch.object(storage.discovery, "scan_themes", return_value=fake):
                target = storage.write_theme(spec, root=root)
            css = (target / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
            self.assertIn('@import url("../Mint-Y/gtk-3.0/gtk.css");', css)
            self.assertNotIn("file://", css)

    def test_write_theme_base_unknown_keeps_relative_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_preset("chiaro", name="Tema Base Sconosciuta")
            spec.base = "Tema-Inesistente"
            with mock.patch.object(storage.discovery, "scan_themes", return_value=[]):
                target = storage.write_theme(spec, root=root)
            css = (target / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
            self.assertIn('@import url("../Tema-Inesistente/gtk-3.0/gtk.css");', css)

    def test_list_user_themes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            storage.write_theme(make_preset("chiaro", name="Zeta"), root=root)
            storage.write_theme(make_preset("chiaro", name="Alfa"), root=root)
            (root / ".hidden").mkdir()
            names = [p.name for p in storage.list_user_themes(root)]
            self.assertEqual(names, ["alfa", "zeta"])


class TestApplier(unittest.TestCase):
    def test_apply_components_with_fake_backend(self):
        calls = []
        components = {
            "cinnamon": "mio-tema",
            "gtk": "mio-tema",
            "metacity": "mio-tema",
            "icons": "Mint-Y",
            "cursor": "DMZ-White",
        }
        with tempfile.TemporaryDirectory() as tmp:
            ini = Path(tmp) / "gtk-3.0" / "settings.ini"
            result = applier.apply_components(
                components,
                font_name="Ubuntu 10",
                settings_ini=ini,
                set_fn=lambda s, k, v: calls.append((s, k, v)) or True,
            )
            self.assertEqual(len(result), 6)
            self.assertIn(("org.cinnamon.theme", "name", "mio-tema"), calls)
            self.assertIn(("org.cinnamon.desktop.wm.preferences", "theme", "mio-tema"), calls)
            self.assertIn(("org.cinnamon.desktop.interface", "icon-theme", "Mint-Y"), calls)
            self.assertIn(("org.cinnamon.desktop.interface", "cursor-theme", "DMZ-White"), calls)
            self.assertIn(("org.cinnamon.desktop.interface", "gtk-theme", "mio-tema"), calls)
            self.assertIn(("org.cinnamon.desktop.interface", "font-name", "Ubuntu 10"), calls)
            parser = configparser.ConfigParser()
            parser.read(ini)
            self.assertEqual(parser.get("Settings", "gtk-theme-name"), "mio-tema")
            self.assertEqual(parser.get("Settings", "gtk-icon-theme-name"), "Mint-Y")
            self.assertEqual(parser.get("Settings", "gtk-cursor-theme-name"), "DMZ-White")
            self.assertEqual(parser.get("Settings", "gtk-font-name"), "Ubuntu 10")

    def test_apply_skips_empty_components(self):
        calls = []
        applier.apply_components({"icons": "Mint-Y"}, set_fn=lambda s, k, v: calls.append(v) or True)
        self.assertEqual(calls, ["Mint-Y"])

    def test_settings_ini_preserves_existing_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            ini = Path(tmp) / "settings.ini"
            ini.write_text("[Settings]\ngtk-application-prefer-dark-theme=true\n", encoding="utf-8")
            applier.write_gtk_settings_ini(ini, "Tema", "Icone", "Cursore", "Ubuntu 10")
            parser = configparser.ConfigParser()
            parser.read(ini)
            self.assertTrue(parser.getboolean("Settings", "gtk-application-prefer-dark-theme"))
            self.assertEqual(parser.get("Settings", "gtk-theme-name"), "Tema")

    def test_backup_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ini = tmp_path / "settings.ini"
            original_ini = "[Settings]\ngtk-theme-name=Mint-Y\ngtk-icon-theme-name=Mint-Y\n"
            ini.write_text(original_ini, encoding="utf-8")
            fake = {
                ("org.cinnamon.desktop.interface", "gtk-theme"): "Mint-Y",
                ("org.cinnamon.desktop.interface", "icon-theme"): "Mint-Y",
                ("org.cinnamon.desktop.interface", "font-name"): "Ubuntu 10",
                ("org.cinnamon.theme", "name"): "Mint-Y",
            }
            backup = applier.save_backup(
                get_fn=lambda s, k: fake.get((s, k)), ini_path=ini, dest=tmp_path / "backup.json"
            )
            self.assertTrue(backup.is_file())
            ini.write_text("[Settings]\ngtk-theme-name=tema-personalizzato\n", encoding="utf-8")
            set_calls = []
            calls = applier.restore_backup(
                set_fn=lambda s, k, v: set_calls.append((s, k, v)) or True,
                ini_path=ini,
                path=backup,
            )
            self.assertIn(("org.cinnamon.desktop.interface", "gtk-theme", "Mint-Y"), set_calls)
            self.assertIn(("org.cinnamon.desktop.interface", "font-name", "Ubuntu 10"), set_calls)
            self.assertIn(("org.cinnamon.theme", "name", "Mint-Y"), set_calls)
            self.assertEqual(ini.read_text(encoding="utf-8"), original_ini)
            self.assertTrue(all(ok for *_x, ok in calls))

    def test_restore_without_backup_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(applier.restore_backup(path=Path(tmp) / "nope.json"), [])

    def test_current_settings_with_fake_get(self):
        fake = {
            ("org.cinnamon.theme", "name"): "Mint-Y",
            ("org.cinnamon.desktop.interface", "icon-theme"): "Mint-Y",
        }
        values = applier.current_settings(get_fn=lambda s, k: fake.get((s, k)))
        self.assertEqual(values, {"cinnamon": "Mint-Y", "icons": "Mint-Y"})


if __name__ == "__main__":
    unittest.main()
