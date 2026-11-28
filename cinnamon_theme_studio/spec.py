from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

CUSTOM = "personalizzato"

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def normalize_hex(value: str) -> str:
    m = _HEX_RE.match(str(value).strip())
    if not m:
        raise ValueError(f"Colore non valido: {value!r} (usa il formato #rrggbb)")
    return "#" + m.group(1).lower()


def is_hex(value: str) -> bool:
    try:
        normalize_hex(value)
        return True
    except ValueError:
        return False


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = normalize_hex(h)
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(c))) for c in rgb))


def mix(c1: str, c2: str, t: float) -> str:
    a = hex_to_rgb(c1)
    b = hex_to_rgb(c2)
    t = max(0.0, min(1.0, t))
    return rgb_to_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def lighten(c: str, amt: float = 0.1) -> str:
    return mix(c, "#ffffff", amt)


def darken(c: str, amt: float = 0.1) -> str:
    return mix(c, "#000000", amt)


def luminance(c: str) -> float:
    r, g, b = (x / 255.0 for x in hex_to_rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def best_text_color(bg: str) -> str:
    return "#000000" if luminance(bg) > 0.45 else "#ffffff"


_FONT_WEIGHTS = {
    "thin": "100", "hairline": "100", "extralight": "200", "ultralight": "200",
    "light": "300", "book": "400", "regular": "400", "normal": "400", "roman": "400",
    "medium": "500", "semibold": "600", "demibold": "600", "bold": "bold",
    "extrabold": "800", "ultrabold": "800", "black": "900", "heavy": "900", "ultra": "900",
}


def parse_font_description(desc: str) -> tuple[str, str | None, str | None, str | None]:
    parts = str(desc).strip().split()
    size: str | None = None
    if parts and re.fullmatch(r"\d+(\.\d+)?(pt|px)?", parts[-1]):
        size = parts[-1]
        if size.replace(".", "").isdigit():
            size += "pt"
        parts = parts[:-1]
    weight: str | None = None
    style: str | None = None
    while parts:
        word = parts[-1].lower()
        if word in ("italic", "oblique"):
            style = word
            parts.pop()
        elif word in _FONT_WEIGHTS:
            weight = _FONT_WEIGHTS[word]
            parts.pop()
        else:
            break
    family = " ".join(parts) if parts else "Sans"
    return family, size, weight, style


def split_font_description(desc: str) -> tuple[str, str | None]:
    family, size, _weight, _style = parse_font_description(desc)
    return family, size


@dataclass(frozen=True)
class ColorRole:
    key: str
    label: str


@dataclass(frozen=True)
class SizeRole:
    key: str
    label: str
    minimum: int
    maximum: int
    default: int


COLOR_ROLES: list[ColorRole] = [
    ColorRole("bg", "Sfondo delle finestre"),
    ColorRole("bg_alt", "Sfondo di menu e riquadri"),
    ColorRole("fg", "Testo principale"),
    ColorRole("fg_disabled", "Testo disabilitato"),
    ColorRole("accent", "Colore accento"),
    ColorRole("accent_fg", "Testo sopra l'accento"),
    ColorRole("selection_bg", "Sfondo della selezione"),
    ColorRole("selection_fg", "Testo della selezione"),
    ColorRole("panel_bg", "Pannello di Cinnamon"),
    ColorRole("panel_fg", "Testo del pannello"),
    ColorRole("title_bg", "Barra del titolo delle finestre"),
    ColorRole("title_fg", "Testo del titolo"),
    ColorRole("border", "Bordi"),
    ColorRole("button_bg", "Sfondo dei pulsanti"),
    ColorRole("button_fg", "Testo dei pulsanti"),
    ColorRole("wbtn_bg", "Sfondo dei 3 bottoni finestra (– ▢ ✕)"),
    ColorRole("wbtn_fg", "Simboli dei 3 bottoni finestra"),
    ColorRole("wbtn_hover_bg", "Bottoni finestra in evidenza (salvo ✕)"),
    ColorRole("wbtn_close_bg", "Sfondo del tasto ✕ (chiudi)"),
    ColorRole("wbtn_close_fg", "Simbolo ✕"),
    ColorRole("wbtn_close_hover_bg", "Sfondo del tasto ✕ in evidenza"),
    ColorRole("success", "Successo"),
    ColorRole("warning", "Avviso"),
    ColorRole("error", "Errore"),
]

FONT_ROLES: list[tuple[str, str]] = [
    ("interface", "Font dell'interfaccia"),
    ("document", "Font dei documenti"),
    ("monospace", "Font a passo fisso (monospace)"),
]

SIZE_ROLES: list[SizeRole] = [
    SizeRole("radius", "Raggio degli angoli", 0, 24, 6),
    SizeRole("padding", "Spazio interno di pulsanti e campi", 0, 24, 6),
    SizeRole("border_width", "Spessore dei bordi", 0, 8, 1),
    SizeRole("title_height", "Altezza della barra del titolo", 16, 48, 26),
    SizeRole("wbtn_size", "Dimensione dei 3 bottoni finestra", 12, 32, 18),
    SizeRole("icon_size", "Dimensione delle icone nell'anteprima", 16, 64, 24),
]

COMPONENT_ROLES: list[tuple[str, str]] = [
    ("cinnamon", "Tema Cinnamon (pannello, menu, notifiche)"),
    ("gtk", "Tema GTK (pulsanti, campi, applicazioni)"),
    ("metacity", "Bordi delle finestre"),
    ("icons", "Tema delle icone"),
    ("cursor", "Tema del cursore"),
]

LIGHT_COLORS: dict[str, str] = {
    "bg": "#fafafa",
    "bg_alt": "#ffffff",
    "fg": "#2e2e2e",
    "fg_disabled": "#9e9e9e",
    "accent": "#6da844",
    "accent_fg": "#ffffff",
    "selection_bg": "#6da844",
    "selection_fg": "#ffffff",
    "panel_bg": "#f0efed",
    "panel_fg": "#2e2e2e",
    "title_bg": "#e6e4e1",
    "title_fg": "#2e2e2e",
    "border": "#c9c7c4",
    "button_bg": "#ffffff",
    "button_fg": "#2e2e2e",
    "wbtn_bg": "#ffffff",
    "wbtn_fg": "#2e2e2e",
    "wbtn_hover_bg": "#6da844",
    "wbtn_close_bg": "#ffffff",
    "wbtn_close_fg": "#2e2e2e",
    "wbtn_close_hover_bg": "#d64541",
    "success": "#3f9e4d",
    "warning": "#e08a00",
    "error": "#d64541",
}

DARK_COLORS: dict[str, str] = {
    "bg": "#1e1e1e",
    "bg_alt": "#2a2a2a",
    "fg": "#e8e8e8",
    "fg_disabled": "#8a8a8a",
    "accent": "#8bc34a",
    "accent_fg": "#202020",
    "selection_bg": "#8bc34a",
    "selection_fg": "#202020",
    "panel_bg": "#1a1a1a",
    "panel_fg": "#e8e8e8",
    "title_bg": "#161616",
    "title_fg": "#f0f0f0",
    "border": "#3a3a3a",
    "button_bg": "#333333",
    "button_fg": "#e8e8e8",
    "wbtn_bg": "#3c3c3c",
    "wbtn_fg": "#e8e8e8",
    "wbtn_hover_bg": "#8bc34a",
    "wbtn_close_bg": "#3c3c3c",
    "wbtn_close_fg": "#e8e8e8",
    "wbtn_close_hover_bg": "#e57373",
    "success": "#4caf50",
    "warning": "#ff9800",
    "error": "#e57373",
}

DEFAULT_FONTS: dict[str, str] = {
    "interface": "Ubuntu 10",
    "document": "Ubuntu 10",
    "monospace": "Ubuntu Mono 10",
}


def make_preset(kind: str, name: str = "Il-Mio-Tema") -> "ThemeSpec":
    colors = dict(DARK_COLORS if kind == "scuro" else LIGHT_COLORS)
    colors["accent_fg"] = best_text_color(colors["accent"])
    colors["selection_fg"] = best_text_color(colors["selection_bg"])
    return ThemeSpec(name=name, dark=(kind == "scuro"), colors=colors, fonts=dict(DEFAULT_FONTS))


@dataclass
class ThemeSpec:
    name: str = "Il-Mio-Tema"
    base: str = ""
    dark: bool = False
    colors: dict[str, str] = field(default_factory=dict)
    fonts: dict[str, str] = field(default_factory=dict)
    sizes: dict[str, int] = field(default_factory=dict)
    components: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        preset = DARK_COLORS if self.dark else LIGHT_COLORS
        for role in COLOR_ROLES:
            self.colors.setdefault(role.key, preset.get(role.key, "#888888"))
        for key, value in DEFAULT_FONTS.items():
            self.fonts.setdefault(key, value)
        for role in SIZE_ROLES:
            self.sizes.setdefault(role.key, role.default)
        defaults = {"cinnamon": CUSTOM, "gtk": CUSTOM, "metacity": CUSTOM, "icons": "", "cursor": ""}
        for key, value in defaults.items():
            self.components.setdefault(key, value)

    def color(self, key: str) -> str:
        return normalize_hex(self.colors.get(key, "#888888"))

    def font(self, key: str) -> str:
        return self.fonts.get(key) or DEFAULT_FONTS.get(key, "Sans 10")

    def size(self, key: str) -> int:
        role = next((r for r in SIZE_ROLES if r.key == key), None)
        value = self.sizes.get(key, role.default if role else 0)
        if role:
            value = max(role.minimum, min(role.maximum, int(value)))
        return int(value)

    def apply_variant(self, kind: str) -> None:
        colors = DARK_COLORS if kind == "scuro" else LIGHT_COLORS
        self.dark = kind == "scuro"
        self.colors = dict(colors)
        self.colors["accent_fg"] = best_text_color(colors["accent"])
        self.colors["selection_fg"] = best_text_color(colors["selection_bg"])

    def slug(self) -> str:
        s = re.sub(r"[^a-z0-9]+", "-", self.name.strip().lower()).strip("-")
        return s or "tema-personalizzato"

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.name.strip():
            errors.append("Il nome del tema non può essere vuoto.")
        for role in COLOR_ROLES:
            value = self.colors.get(role.key, "")
            if not is_hex(value):
                errors.append(f"Colore non valido per «{role.label}»: {value!r}")
        for key, label in FONT_ROLES:
            if not self.fonts.get(key, "").strip():
                errors.append(f"Il font «{label}» non può essere vuoto.")
        for role in SIZE_ROLES:
            value = self.sizes.get(role.key)
            if value is None or not (role.minimum <= int(value) <= role.maximum):
                errors.append(f"Valore fuori intervallo per «{role.label}»: {value!r}")
        return errors

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "base": self.base,
            "dark": self.dark,
            "colors": dict(self.colors),
            "fonts": dict(self.fonts),
            "sizes": dict(self.sizes),
            "components": dict(self.components),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ThemeSpec":
        return cls(
            name=str(data.get("name", "Il-Mio-Tema")),
            base=str(data.get("base", "")),
            dark=bool(data.get("dark", False)),
            colors={str(k): str(v) for k, v in (data.get("colors") or {}).items()},
            fonts={str(k): str(v) for k, v in (data.get("fonts") or {}).items()},
            sizes={str(k): int(v) for k, v in (data.get("sizes") or {}).items()},
            components={str(k): str(v) for k, v in (data.get("components") or {}).items()},
        )

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "ThemeSpec":
        return cls.from_dict(json.loads(text))

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "ThemeSpec | None":
        path = Path(path)
        if not path.is_file():
            return None
        try:
            return cls.from_json(path.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError, TypeError):
            return None
