import unittest
import xml.etree.ElementTree as ET

from cinnamon_theme_studio.generator import (
    PV_SCOPE,
    build_theme_files,
    generate_cinnamon_css,
    generate_gtk_css,
    generate_index_theme,
    generate_metacity_xml,
    generate_preview_css,
    generate_shell_css,
)
from cinnamon_theme_studio.spec import COLOR_ROLES, ThemeSpec, make_preset


class TestGtkCss(unittest.TestCase):
    def setUp(self):
        self.spec = make_preset("chiaro", name="Test")

    def test_define_colors(self):
        css = generate_gtk_css(self.spec)
        self.assertIn(f"@define-color theme_bg_color {self.spec.color('bg')};", css)
        self.assertIn(f"@define-color theme_accent {self.spec.color('accent')};", css)

    def test_button_rules_and_sizes(self):
        css = generate_gtk_css(self.spec)
        self.assertIn("button:hover", css)
        self.assertIn("button:disabled", css)
        self.assertIn(f"border-radius: {self.spec.size('radius')}px;", css)
        self.assertIn(f"padding: {self.spec.size('padding')}px", css)

    def test_base_import(self):
        spec = make_preset("scuro")
        spec.base = "Mint-Y-Dark"
        css = generate_gtk_css(spec)
        self.assertIn('@import url("../Mint-Y-Dark/gtk-3.0/gtk.css");', css)
        self.assertIn("@define-color", css.split("@import")[1])
        plain = generate_gtk_css(make_preset("scuro"))
        self.assertNotIn("@import", plain)

    def test_base_import_absolute_path(self):
        spec = make_preset("scuro")
        spec.base = "Mint-Y"
        css = generate_gtk_css(spec, base_path="/usr/share/themes/Mint-Y")
        self.assertIn('@import url("file:///usr/share/themes/Mint-Y/gtk-3.0/gtk.css");', css)
        cinn = generate_cinnamon_css(spec, base_path="/usr/share/themes/Mint-Y")
        self.assertIn('@import url("file:///usr/share/themes/Mint-Y/cinnamon/cinnamon.css");', cinn)


class TestCinnamonCss(unittest.TestCase):
    def test_selectors(self):
        css = generate_cinnamon_css(make_preset("chiaro"))
        for sel in ("#panel", ".panel-button", ".popup-menu-item", ".applet-box", ".button", ".tooltip"):
            self.assertIn(sel, css)

    def test_base_import(self):
        spec = make_preset("chiaro")
        spec.base = "Mint-Y"
        css = generate_cinnamon_css(spec)
        self.assertIn('@import url("../Mint-Y/cinnamon/cinnamon.css");', css)


class TestPreviewCss(unittest.TestCase):
    def test_extra_selectors_and_swatches(self):
        spec = make_preset("scuro")
        css = generate_preview_css(spec)
        self.assertIn(".pv-titlebar", css)
        self.assertIn(".pv-panel", css)
        self.assertIn("button.demo-hover", css)
        for role in COLOR_ROLES:
            self.assertIn(f".pv-sw-{role.key} {{ background-color: {spec.color(role.key)}; }}", css)
        self.assertIn("button:hover", css)

    def test_preview_strips_import(self):
        spec = make_preset("scuro")
        spec.base = "Material"
        css = generate_preview_css(spec)
        self.assertNotIn("@import", css)
        self.assertIn("@define-color cts_theme_bg_color", css)

    def test_preview_selectors_scoped_under_root(self):
        spec = make_preset("scuro")
        css = generate_preview_css(spec)
        self.assertIn(".cts-pv-root {", css)
        self.assertNotIn("@theme_bg_color", css)
        for line in css.splitlines():
            s = line.strip()
            if s and not s.startswith("@") and not s.startswith("/*") and "{" in s:
                selector = s.split("{", 1)[0]
                for part in selector.split(","):
                    p = part.strip()
                    self.assertTrue(
                        p == ".cts-pv-root" or p.startswith(".cts-pv-root "),
                        f"selettore non scoped: {p!r} in {s!r}",
                    )
        self.assertIn(".cts-pv-root button:hover", css)
        self.assertIn(".cts-pv-root, .cts-pv-root *", css)

    def test_preview_title_and_selection_colors(self):
        spec = make_preset("chiaro")
        css = generate_preview_css(spec)
        self.assertIn(f".cts-pv-root .pv-title {{ color: {spec.color('title_fg')};", css)
        self.assertIn(".cts-pv-root *:selected, .cts-pv-root selection {", css)
        self.assertIn("@cts_theme_selected_bg_color", css)
        hover_label_rule = next(
            l for l in css.splitlines() if ".pv-menu-item.demo-hover label" in l
        )
        self.assertIn(f"color: {spec.color('accent_fg')};", hover_label_rule)

    def test_preview_font_rules(self):
        spec = make_preset("chiaro")
        css = generate_preview_css(spec)
        self.assertIn('font-family: "Ubuntu";', css)
        self.assertIn("font-size: 10pt;", css)
        self.assertIn('.cts-pv-root .pv-font-mono { font-family: "Ubuntu Mono"; font-size: 10pt; }', css)
        spec.fonts["interface"] = "Noto Sans 12"
        css = generate_preview_css(spec)
        self.assertIn('font-family: "Noto Sans";', css)
        self.assertIn("font-size: 12pt;", css)
        spec.fonts["interface"] = "Noto Serif Bold Italic 14"
        css = generate_preview_css(spec)
        self.assertIn('font-family: "Noto Serif";', css)
        self.assertIn("font-weight: bold;", css)
        self.assertIn("font-style: italic;", css)
        self.assertIn("font-size: 14pt;", css)
        self.assertNotIn('"Noto Serif Bold Italic"', css)

    def test_preview_window_buttons_use_own_roles(self):
        spec = make_preset("chiaro")
        css = generate_preview_css(spec)
        wbtn_line = next(l for l in css.splitlines() if l.strip().startswith(".cts-pv-root .pv-wbtn {"))
        self.assertIn(f"background-color: {spec.color('wbtn_bg')};", wbtn_line)
        self.assertIn(f"color: {spec.color('wbtn_fg')};", wbtn_line)
        self.assertIn(f"min-width: {spec.size('wbtn_size')}px;", wbtn_line)
        hover_line = next(l for l in css.splitlines() if ".pv-wbtn:hover" in l)
        self.assertIn(f"background-color: {spec.color('wbtn_hover_bg')};", hover_line)
        close_line = next(l for l in css.splitlines() if l.strip().startswith(".cts-pv-root .pv-wbtn.close {"))
        self.assertIn(f"background-color: {spec.color('wbtn_close_bg')};", close_line)
        self.assertIn(f"color: {spec.color('wbtn_close_fg')};", close_line)
        close_hover = next(l for l in css.splitlines() if ".pv-wbtn.close:hover" in l)
        self.assertIn(f"background-color: {spec.color('wbtn_close_hover_bg')};", close_hover)


class TestMetacityXml(unittest.TestCase):
    def setUp(self):
        self.spec = make_preset("scuro", name="Tema Metacity")

    def test_v3_structure(self):
        xml = generate_metacity_xml(self.spec, version=3)
        root = ET.fromstring(xml)
        self.assertEqual(root.tag, "metacity_theme")
        self.assertEqual(root.get("version"), "3.0")
        self.assertIsNotNone(root.find("frame_geometry"))
        self.assertIsNotNone(root.find("frame_style_set"))
        title_height = root.find("frame_geometry").find("distance[@name='title_height']")
        self.assertEqual(title_height.get("value"), str(self.spec.size("title_height")))
        button_width = root.find("frame_geometry").find("distance[@name='button_width']")
        self.assertEqual(button_width.get("value"), str(self.spec.size("wbtn_size")))
        close_normal = root.find(".//draw_ops[@name='btn_close_normal']")
        self.assertIn(self.spec.color("wbtn_close_bg"), close_normal.find("rectangle").get("color"))
        close_prelight = root.find(".//draw_ops[@name='btn_close_prelight']")
        self.assertIn(self.spec.color("wbtn_close_hover_bg"), close_prelight.find("rectangle").get("color"))
        title = root.find(".//piece[@position='title']/draw_ops/title")
        self.assertEqual(title.get("color"), self.spec.color("title_fg"))
        buttons = root.findall(".//button[@function='close']")
        self.assertEqual({b.get("state") for b in buttons}, {"normal", "prelight", "pressed"})
        frames = root.findall(".//window_frame[@name='normal']")
        self.assertEqual({f.get("focused") for f in frames}, {"yes", "no"})

    def test_v1_structure(self):
        xml = generate_metacity_xml(self.spec, version=1)
        root = ET.fromstring(xml)
        self.assertIsNone(root.get("version"))
        self.assertIsNotNone(root.find("frame_style"))
        self.assertIsNotNone(root.find("window_frame[@name='normal']"))
        self.assertIsNone(root.find("frame_style_set"))

    def test_both_versions_wellformed(self):
        for v in (1, 3):
            ET.fromstring(generate_metacity_xml(self.spec, version=v))


class TestIndexThemeAndFiles(unittest.TestCase):
    def test_index_theme(self):
        spec = make_preset("chiaro", name="Il Mio Tema")
        text = generate_index_theme(spec)
        self.assertIn("[X-Theme]", text)
        self.assertIn("Name=Il Mio Tema", text)

    def test_build_theme_files_keys(self):
        files = build_theme_files(make_preset("chiaro"))
        self.assertEqual(
            set(files),
            {
                "index.theme",
                "cinnamon/cinnamon.css",
                "gtk-3.0/gtk.css",
                "metacity-1/metacity-theme-3.xml",
                "metacity-1/metacity-theme-1.xml",
            },
        )
        for content in files.values():
            self.assertTrue(content.strip())

    def test_build_theme_files_with_base_path(self):
        spec = make_preset("chiaro")
        spec.base = "Mint-Y"
        files = build_theme_files(spec, base_path="/usr/share/themes/Mint-Y")
        self.assertIn("file:///usr/share/themes/Mint-Y/gtk-3.0/gtk.css", files["gtk-3.0/gtk.css"])
        self.assertIn("file:///usr/share/themes/Mint-Y/cinnamon/cinnamon.css", files["cinnamon/cinnamon.css"])

    def test_build_theme_files_with_relative_base(self):
        spec = make_preset("chiaro")
        spec.base = "Mint-Y"
        files = build_theme_files(spec, base_rel="Mint-Y")
        self.assertIn('@import url("../Mint-Y/gtk-3.0/gtk.css");', files["gtk-3.0/gtk.css"])
        self.assertIn('@import url("../Mint-Y/cinnamon/cinnamon.css");', files["cinnamon/cinnamon.css"])

    def test_shell_css_follows_base_colors(self):
        css = generate_shell_css()
        self.assertNotIn("@define-color", css)
        self.assertIn(f"{PV_SCOPE} {{ background-color: @theme_bg_color;", css)
        self.assertIn("@theme_selected_bg_color", css)
        for line in css.splitlines():
            s = line.strip()
            if s and "{" in s:
                self.assertTrue(s.startswith(PV_SCOPE), f"non scoped: {s!r}")


if __name__ == "__main__":
    unittest.main()
