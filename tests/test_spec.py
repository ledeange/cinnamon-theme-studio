import unittest

from cinnamon_theme_studio.spec import (
    COLOR_ROLES,
    SIZE_ROLES,
    ThemeSpec,
    best_text_color,
    darken,
    is_hex,
    lighten,
    make_preset,
    mix,
    normalize_hex,
    split_font_description,
)


class TestColorMath(unittest.TestCase):
    def test_normalize_hex(self):
        self.assertEqual(normalize_hex("#A1B2C3"), "#a1b2c3")
        self.assertEqual(normalize_hex("a1b2c3"), "#a1b2c3")
        with self.assertRaises(ValueError):
            normalize_hex("#12345")
        with self.assertRaises(ValueError):
            normalize_hex("rosso")

    def test_is_hex(self):
        self.assertTrue(is_hex("#ffffff"))
        self.assertFalse(is_hex("#fff"))
        self.assertFalse(is_hex("nope"))

    def test_mix_bounds(self):
        self.assertEqual(mix("#000000", "#ffffff", 0.0), "#000000")
        self.assertEqual(mix("#000000", "#ffffff", 1.0), "#ffffff")
        self.assertEqual(mix("#000000", "#ffffff", 0.5), "#808080")

    def test_lighten_darken(self):
        self.assertEqual(lighten("#000000", 1.0), "#ffffff")
        self.assertEqual(darken("#ffffff", 1.0), "#000000")

    def test_best_text_color(self):
        self.assertEqual(best_text_color("#ffffff"), "#000000")
        self.assertEqual(best_text_color("#000000"), "#ffffff")

    def test_split_font_description(self):
        self.assertEqual(split_font_description("Ubuntu 10"), ("Ubuntu", "10pt"))
        self.assertEqual(split_font_description("Ubuntu Mono 10.5"), ("Ubuntu Mono", "10.5pt"))
        self.assertEqual(split_font_description("Noto Sans 11px"), ("Noto Sans", "11px"))
        self.assertEqual(split_font_description("Sans"), ("Sans", None))
        self.assertEqual(split_font_description("  "), ("Sans", None))

    def test_parse_font_description_with_style(self):
        from cinnamon_theme_studio.spec import parse_font_description

        self.assertEqual(
            parse_font_description("Noto Serif Bold 12"),
            ("Noto Serif", "12pt", "bold", None),
        )
        self.assertEqual(
            parse_font_description("Ubuntu Italic 10"),
            ("Ubuntu", "10pt", None, "italic"),
        )
        self.assertEqual(
            parse_font_description("Cantarell 11"),
            ("Cantarell", "11pt", None, None),
        )


class TestThemeSpec(unittest.TestCase):
    def test_defaults_filled(self):
        spec = ThemeSpec()
        for role in COLOR_ROLES:
            self.assertTrue(is_hex(spec.color(role.key)))
        self.assertEqual(spec.size("radius"), 6)
        self.assertIn("cinnamon", spec.components)

    def test_size_clamped(self):
        spec = ThemeSpec(sizes={"radius": 999})
        role = next(r for r in SIZE_ROLES if r.key == "radius")
        self.assertEqual(spec.size("radius"), role.maximum)

    def test_slug(self):
        self.assertEqual(ThemeSpec(name="Il Mio Tema!").slug(), "il-mio-tema")
        self.assertEqual(ThemeSpec(name="---").slug(), "tema-personalizzato")
        self.assertEqual(ThemeSpec(name="Tema_ accentuato 2024").slug(), "tema-accentuato-2024")

    def test_validate_ok(self):
        self.assertEqual(make_preset("chiaro").validate(), [])
        self.assertEqual(make_preset("scuro").validate(), [])

    def test_validate_errors(self):
        spec = ThemeSpec(name=" ", colors={"bg": "rosso"}, sizes={"radius": 9999})
        errors = spec.validate()
        self.assertTrue(any("nome" in e for e in errors))
        self.assertTrue(any("Sfondo delle finestre" in e for e in errors))
        self.assertTrue(any("Raggio" in e for e in errors))

    def test_json_roundtrip(self):
        spec = make_preset("scuro", name="Tema Test")
        spec.components["icons"] = "Mint-Y"
        clone = ThemeSpec.from_json(spec.to_json())
        self.assertEqual(clone.to_dict(), spec.to_dict())

    def test_apply_variant(self):
        spec = make_preset("chiaro", name="Test Variante")
        self.assertFalse(spec.dark)
        spec.apply_variant("scuro")
        self.assertTrue(spec.dark)
        self.assertEqual(spec.color("bg"), "#1e1e1e")
        self.assertTrue(is_hex(spec.color("bg")))
        spec.apply_variant("chiaro")
        self.assertFalse(spec.dark)
        self.assertEqual(spec.color("bg"), "#fafafa")

    def test_presets_have_distinct_accent_fg(self):
        light = make_preset("chiaro")
        dark = make_preset("scuro")
        self.assertEqual(light.color("accent_fg"), best_text_color(light.color("accent")))
        self.assertEqual(dark.color("accent_fg"), best_text_color(dark.color("accent")))


if __name__ == "__main__":
    unittest.main()
