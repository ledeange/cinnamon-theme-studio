from __future__ import annotations

import datetime
import re

from .spec import (
    COLOR_ROLES,
    ThemeSpec,
    best_text_color,
    darken,
    lighten,
    mix,
    normalize_hex,
    parse_font_description,
    split_font_description,
)


def _font_rules(font: str) -> list[str]:
    family, size, weight, style = parse_font_description(font)
    rules = [f'  font-family: "{family}";']
    if weight:
        rules.append(f"  font-weight: {weight};")
    if style:
        rules.append(f"  font-style: {style};")
    if size:
        rules.append(f"  font-size: {size};")
    return rules


def _font_decl(font: str) -> str:
    family, size, weight, style = parse_font_description(font)
    decl = f'font-family: "{family}";'
    if weight:
        decl += f" font-weight: {weight};"
    if style:
        decl += f" font-style: {style};"
    if size:
        decl += f" font-size: {size};"
    return decl

HEADER = "Generato da Cinnamon Theme Studio"

PV_SCOPE = ".cts-pv-root"


def _colors(spec: ThemeSpec) -> dict[str, str]:
    return {role.key: normalize_hex(spec.colors.get(role.key, "#888888")) for role in COLOR_ROLES}


def _derived(c: dict[str, str]) -> dict[str, str]:
    accent = c["accent"]
    accent_fg = c["accent_fg"] or best_text_color(accent)
    button_bg = c["button_bg"]
    bg = c["bg"]
    fg = c["fg"]
    d: dict[str, str] = {}
    d["accent_fg"] = accent_fg
    d["button_hover"] = mix(button_bg, accent, 0.22)
    d["button_active"] = mix(accent, fg, 0.12)
    d["insensitive_bg"] = mix(bg, fg, 0.06)
    d["insensitive_fg"] = c["fg_disabled"]
    d["hover_bg"] = mix(c["bg_alt"], accent, 0.18)
    d["title_unfocused_bg"] = mix(c["title_bg"], bg, 0.45)
    d["title_unfocused_fg"] = c["fg_disabled"]
    d["scrollbar"] = mix(fg, bg, 0.35)
    d["shadow"] = darken(bg, 0.25)
    return d


def _import_line(spec: ThemeSpec, component: str, filename: str, base_path: str | None = None, base_rel: str | None = None) -> str | None:
    if not spec.base:
        return None
    if base_rel:
        return f'@import url("../{base_rel}/{component}/{filename}");'
    if base_path:
        return f'@import url("file://{base_path}/{component}/{filename}");'
    return f'@import url("../{spec.base}/{component}/{filename}");'


def _gtk_defines(spec: ThemeSpec, c: dict[str, str], d: dict[str, str]) -> list[str]:
    return [
        f"@define-color theme_bg_color {c['bg']};",
        f"@define-color theme_fg_color {c['fg']};",
        f"@define-color theme_base_color {c['bg_alt']};",
        f"@define-color theme_selected_bg_color {c['selection_bg']};",
        f"@define-color theme_selected_fg_color {c['selection_fg']};",
        f"@define-color insensitive_bg_color {d['insensitive_bg']};",
        f"@define-color insensitive_fg_color {d['insensitive_fg']};",
        f"@define-color borders {c['border']};",
        f"@define-color theme_button_bg {c['button_bg']};",
        f"@define-color theme_button_fg {c['button_fg']};",
        f"@define-color theme_button_hover {d['button_hover']};",
        f"@define-color theme_button_active {d['button_active']};",
        f"@define-color theme_title_bg {c['title_bg']};",
        f"@define-color theme_title_fg {c['title_fg']};",
        f"@define-color theme_panel_bg {c['panel_bg']};",
        f"@define-color theme_panel_fg {c['panel_fg']};",
        f"@define-color theme_accent {c['accent']};",
        f"@define-color theme_accent_fg {d['accent_fg']};",
        f"@define-color success_color {c['success']};",
        f"@define-color warning_color {c['warning']};",
        f"@define-color error_color {c['error']};",
    ]


def generate_gtk_css(spec: ThemeSpec, base_path: str | None = None, base_rel: str | None = None) -> str:
    c = _colors(spec)
    d = _derived(c)
    r = spec.size("radius")
    p = spec.size("padding")
    bw = spec.size("border_width")
    font = spec.font("interface")
    lines: list[str] = [f"/* {HEADER}: gtk-3.0/gtk.css */"]
    import_line = _import_line(spec, "gtk-3.0", "gtk.css", base_path, base_rel)
    if import_line:
        lines.append(import_line)
    lines += _gtk_defines(spec, c, d)
    lines += [
        "",
        "* {",
        *_font_rules(font),
        "}",
        "window, dialog, .background {",
        "  background-color: @theme_bg_color;",
        "  color: @theme_fg_color;",
        "}",
        "label { color: @theme_fg_color; }",
        "label:disabled { color: @insensitive_fg_color; }",
        "button {",
        "  background-color: @theme_button_bg;",
        "  color: @theme_button_fg;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px {p + 4}px;",
        "}",
        "button:hover { background-color: @theme_button_hover; }",
        "button:active, button:checked, button:checked:hover {",
        "  background-color: @theme_accent;",
        "  color: @theme_accent_fg;",
        "}",
        "button:disabled {",
        "  background-color: @insensitive_bg_color;",
        "  color: @insensitive_fg_color;",
        "}",
        "button.suggested-action { background-color: @theme_accent; color: @theme_accent_fg; }",
        "button.destructive-action { background-color: @error_color; color: #ffffff; }",
        "entry, spinbutton {",
        "  background-color: @theme_base_color;",
        "  color: @theme_fg_color;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px;",
        "}",
        "entry:focus { border-color: @theme_accent; }",
        "entry:disabled { background-color: @insensitive_bg_color; color: @insensitive_fg_color; }",
        "menu, .menu {",
        "  background-color: @theme_base_color;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        "}",
        "menuitem, menuitem:hover, .menu-item:hover { padding: 6px 12px; }",
        "menuitem:hover, menuitem:selected {",
        "  background-color: @theme_accent;",
        "  color: @theme_accent_fg;",
        "}",
        "menubar { background-color: @theme_panel_bg; color: @theme_panel_fg; }",
        "menubar menuitem:hover { background-color: @theme_accent; color: @theme_accent_fg; }",
        "headerbar {",
        "  background-color: @theme_title_bg;",
        "  color: @theme_title_fg;",
        f"  border-bottom: {bw}px solid @borders;",
        f"  padding: {p}px;",
        "}",
        "headerbar button { padding: 2px 8px; }",
        "*:selected, selection {",
        "  background-color: @theme_selected_bg_color;",
        "  color: @theme_selected_fg_color;",
        "}",
        "progressbar trough { background-color: @insensitive_bg_color; border-radius: 9999px; }",
        "progressbar progress { background-color: @theme_accent; border-radius: 9999px; }",
        "switch { background-color: @insensitive_bg_color; border-radius: 9999px; }",
        "switch:checked { background-color: @theme_accent; }",
        "switch slider { background-color: @theme_button_bg; border-radius: 9999px; }",
        "scrollbar { background-color: transparent; }",
        f"scrollbar slider {{ background-color: {d['scrollbar']}; border-radius: {r}px; }}",
        "check:checked, radio:checked { color: @theme_accent; }",
        "tooltip, .tooltip {",
        "  background-color: @theme_title_bg;",
        "  color: @theme_title_fg;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px;",
        "}",
        "view, treeview { background-color: @theme_base_color; color: @theme_fg_color; }",
        "paned separator { background-color: @borders; }",
        "",
    ]
    return "\n".join(lines)


def generate_cinnamon_css(spec: ThemeSpec, base_path: str | None = None, base_rel: str | None = None) -> str:
    c = _colors(spec)
    d = _derived(c)
    r = spec.size("radius")
    p = spec.size("padding")
    bw = spec.size("border_width")
    font = spec.font("interface")
    lines: list[str] = [f"/* {HEADER}: cinnamon/cinnamon.css */"]
    import_line = _import_line(spec, "cinnamon", "cinnamon.css", base_path, base_rel)
    if import_line:
        lines.append(import_line)
    lines += _gtk_defines(spec, c, d)
    lines += [
        "",
        "stage {",
        "  color: @theme_fg_color;",
        *_font_rules(font),
        "}",
        "#panel, .panel {",
        "  background-color: @theme_panel_bg;",
        "  color: @theme_panel_fg;",
        f"  border-top: {bw}px solid @borders;",
        "}",
        ".panel-button, #panel .panel-button {",
        "  color: @theme_panel_fg;",
        f"  border-radius: {r}px;",
        f"  padding: 4px 10px;",
        "}",
        ".panel-button:hover, #panel .panel-button:hover, .panel-button:active {",
        "  background-color: @theme_accent;",
        "  color: @theme_accent_fg;",
        "}",
        ".applet-box { color: @theme_panel_fg; padding: 4px 8px; }",
        ".applet-box:hover { background-color: @theme_button_hover; color: @theme_button_fg; }",
        ".applet-label { color: @theme_panel_fg; }",
        "#menu, .popup-menu, .popup-menu-content {",
        "  background-color: @theme_base_color;",
        "  color: @theme_fg_color;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        "}",
        ".popup-menu-item:hover, .menu-item:hover,",
        ".menu-application-button:hover, .menu-category-button:hover,",
        ".menu-application-button-selected, .menu-category-button-selected {",
        "  background-color: @theme_accent;",
        "  color: @theme_accent_fg;",
        "}",
        ".menu-application-button, .menu-category-button, .popup-menu-item {",
        f"  border-radius: {r}px;",
        f"  padding: {p}px {p + 6}px;",
        "}",
        ".button {",
        "  background-color: @theme_button_bg;",
        "  color: @theme_button_fg;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px {p + 4}px;",
        "}",
        ".button:hover { background-color: @theme_button_hover; }",
        ".button:active { background-color: @theme_accent; color: @theme_accent_fg; }",
        ".entry, StEntry {",
        "  background-color: @theme_base_color;",
        "  color: @theme_fg_color;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px;",
        "}",
        ".tooltip {",
        "  background-color: @theme_title_bg;",
        "  color: @theme_title_fg;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        f"  padding: {p}px;",
        "}",
        ".notification, #notification {",
        "  background-color: @theme_base_color;",
        "  color: @theme_fg_color;",
        f"  border: {bw}px solid @borders;",
        f"  border-radius: {r}px;",
        "}",
        "*:selected { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }",
        ".scroll-bar .slider, .scroll-bar.vertical .slider {",
        f"  background-color: {d['scrollbar']};",
        f"  border-radius: {r}px;",
        "}",
        ".check-box:checked, .radio-button:checked { color: @theme_accent; }",
        "",
    ]
    return "\n".join(lines)


def scope_css_for_preview(css: str) -> str:
    defined = re.findall(r"@define-color\s+([A-Za-z_][\w-]*)", css)
    rename = {name: f"cts_{name}" for name in defined}
    out: list[str] = []
    for line in css.splitlines():
        stripped = line.strip()
        if stripped.startswith("@define-color"):
            m = re.match(r"@define-color\s+([A-Za-z_][\w-]*)\s+(.*?);\s*$", stripped)
            if m:
                out.append(f"@define-color {rename.get(m.group(1), m.group(1))} {m.group(2)};")
                continue
            out.append(line)
            continue
        if stripped.startswith("@"):
            out.append(line)
            continue
        for name, new in rename.items():
            line = re.sub(rf"@{re.escape(name)}\b", f"@{new}", line)
        if "{" in stripped and not stripped.startswith("}"):
            selector, rest = line.split("{", 1)
            parts = [p.strip() for p in selector.split(",") if p.strip()]
            scoped = []
            for part in parts:
                if part == PV_SCOPE:
                    scoped.append(part)
                elif part == "*":
                    scoped.append(f"{PV_SCOPE}, {PV_SCOPE} *")
                else:
                    scoped.append(f"{PV_SCOPE} {part}")
            line = ", ".join(scoped) + " {" + rest
        out.append(line)
    return "\n".join(out)


def generate_preview_css(spec: ThemeSpec) -> str:
    c = _colors(spec)
    d = _derived(c)
    r = spec.size("radius")
    p = spec.size("padding")
    bw = spec.size("border_width")
    ws = spec.size("wbtn_size")
    doc_decl = _font_decl(spec.font("document"))
    mono_decl = _font_decl(spec.font("monospace"))
    gtk_css = generate_gtk_css(spec)
    gtk_css = "\n".join(line for line in gtk_css.splitlines() if not line.lstrip().startswith("@import"))
    lines = [gtk_css]
    lines += [
        "/* Regole dedicate all'anteprima */",
        f"{PV_SCOPE} {{ background-color: {c['bg']}; padding: 16px; }}",
        f".pv-panel {{ background-color: {c['panel_bg']}; color: {c['panel_fg']}; border-radius: {r}px; padding: 4px 8px; }}",
        f".pv-pbtn {{ background-color: transparent; color: {c['panel_fg']}; border: none; border-radius: {r}px; padding: 4px 10px; }}",
        f".pv-pbtn:hover, .pv-pbtn.demo-hover {{ background-color: {c['accent']}; color: {d['accent_fg']}; }}",
        f".pv-applet {{ color: {c['panel_fg']}; padding: 4px 8px; }}",
        f".pv-menu {{ background-color: {c['bg_alt']}; color: {c['fg']}; border: {bw}px solid {c['border']}; border-radius: {r}px; padding: 4px; }}",
        f".pv-menu-item {{ color: {c['fg']}; border-radius: {r}px; padding: 6px 12px; }}",
        f".pv-menu-item.demo-hover, .pv-menu-item:hover {{ background-color: {c['accent']}; color: {d['accent_fg']}; }}",
        f".pv-window {{ background-color: {c['bg']}; color: {c['fg']}; border: {bw}px solid {c['border']}; border-radius: {r + 2}px; }}",
        f".pv-titlebar {{ background-color: {c['title_bg']}; color: {c['title_fg']}; padding: 4px 8px; border-radius: {r + 2}px {r + 2}px 0 0; }}",
        f".pv-title {{ color: {c['title_fg']}; font-weight: bold; }}",
        f".pv-applet label {{ color: {c['panel_fg']}; }}",
        f".pv-menu-item label {{ color: {c['fg']}; }}",
        f".pv-menu-item.demo-hover label, .pv-menu-item:hover label {{ color: {d['accent_fg']}; }}",
        f".pv-wbtn {{ background-color: {c['wbtn_bg']}; color: {c['wbtn_fg']}; border: {bw}px solid {c['border']}; border-radius: {r}px; padding: 2px 8px; min-width: {ws}px; min-height: {ws}px; }}",
        f".pv-wbtn:hover, .pv-wbtn.demo-hover {{ background-color: {c['wbtn_hover_bg']}; color: {d['accent_fg']}; }}",
        f".pv-wbtn.close {{ background-color: {c['wbtn_close_bg']}; color: {c['wbtn_close_fg']}; }}",
        f".pv-wbtn.close:hover, .pv-wbtn.close.demo-hover {{ background-color: {c['wbtn_close_hover_bg']}; color: #ffffff; }}",
        f".pv-font-doc {{ {doc_decl} }}",
        f".pv-font-mono {{ {mono_decl} }}",
        f"button.demo-hover {{ background-color: {d['button_hover']}; }}",
        f"button.demo-active {{ background-color: {d['button_active']}; color: {d['accent_fg']}; }}",
        f".pv-content {{ padding: 12px; }}",
        f".pv-swatch {{ border: 1px solid {c['border']}; border-radius: 4px; min-width: 42px; min-height: 24px; }}",
    ]
    for role in COLOR_ROLES:
        lines.append(f".pv-sw-{role.key} {{ background-color: {c[role.key]}; }}")
    lines.append("")
    return scope_css_for_preview("\n".join(lines))


def _frame_geometry(spec: ThemeSpec) -> str:
    c = _colors(spec)
    th = spec.size("title_height")
    bw = max(1, spec.size("border_width"))
    btn = spec.size("wbtn_size")
    rounded = "true" if spec.size("radius") > 0 else "false"
    return f"""  <frame_geometry name="normal" has_title="true" rounded_top_left="{rounded}" rounded_top_right="{rounded}" rounded_bottom_left="false" rounded_bottom_right="false">
    <distance name="left_width" value="{bw}"/>
    <distance name="right_width" value="{bw}"/>
    <distance name="bottom_height" value="{bw}"/>
    <distance name="title_height" value="{th}"/>
    <distance name="left_titlebar_edge" value="6"/>
    <distance name="right_titlebar_edge" value="6"/>
    <distance name="button_width" value="{btn}"/>
    <distance name="button_height" value="{btn}"/>
    <border name="title_border" left="8" right="8" top="4" bottom="2"/>
    <border name="button_border" left="2" right="2" top="2" bottom="2"/>
  </frame_geometry>"""


def _draw_ops(spec: ThemeSpec) -> str:
    c = _colors(spec)
    d = _derived(c)
    accent = c["accent"]
    accent_fg = d["accent_fg"]
    btn_bg = c["wbtn_bg"]
    btn_fg = c["wbtn_fg"]
    btn_hover = c["wbtn_hover_bg"]
    btn_active = d["button_active"]
    error = c["error"]
    title_bg = c["title_bg"]
    title_fg = c["title_fg"]
    bg = c["bg"]
    border = c["border"]
    t_unf_bg = d["title_unfocused_bg"]
    t_unf_fg = d["title_unfocused_fg"]

    def button_op(bg_color: str, symbol: str, symbol_color: str) -> str:
        return (
            f'<rectangle x1="0" y1="0" x2="width" y2="height" color="{bg_color}"/>'
            + symbol.replace("SYMBOL", symbol_color)
        )

    close_x = (
        '<line width="2" color="SYMBOL" x1="width/2-4" y1="height/2-4" x2="width/2+4" y2="height/2+4"/>'
        '<line width="2" color="SYMBOL" x1="width/2+4" y1="height/2-4" x2="width/2-4" y2="height/2+4"/>'
    )
    min_line = '<line width="2" color="SYMBOL" x1="width/2-5" y1="height/2+3" x2="width/2+5" y2="height/2+3"/>'
    max_square = (
        '<line width="2" color="SYMBOL" x1="width/2-4" y1="height/2-3" x2="width/2+4" y2="height/2-3"/>'
        '<line width="2" color="SYMBOL" x1="width/2+4" y1="height/2-3" x2="width/2+4" y2="height/2+4"/>'
        '<line width="2" color="SYMBOL" x1="width/2+4" y1="height/2+4" x2="width/2-4" y2="height/2+4"/>'
        '<line width="2" color="SYMBOL" x1="width/2-4" y1="height/2+4" x2="width/2-4" y2="height/2-3"/>'
    )
    menu_lines = (
        '<line width="2" color="SYMBOL" x1="width/2-5" y1="height/2-4" x2="width/2+5" y2="height/2-4"/>'
        '<line width="2" color="SYMBOL" x1="width/2-5" y1="height/2" x2="width/2+5" y2="height/2"/>'
        '<line width="2" color="SYMBOL" x1="width/2-5" y1="height/2+4" x2="width/2+5" y2="height/2+4"/>'
    )

    def btn(name: str, symbol_tpl: str, hover_bg: str, hover_sym: str,
            normal_bg: str | None = None, normal_sym: str | None = None) -> str:
        normal_bg = normal_bg or btn_bg
        normal_sym = normal_sym or btn_fg
        return f"""  <draw_ops name="btn_{name}_normal">{button_op(normal_bg, symbol_tpl, normal_sym)}</draw_ops>
  <draw_ops name="btn_{name}_prelight">{button_op(hover_bg, symbol_tpl, hover_sym)}</draw_ops>
  <draw_ops name="btn_{name}_pressed">{button_op(btn_active, symbol_tpl, accent_fg)}</draw_ops>"""

    parts = [
        f'  <draw_ops name="frame_entire"><rectangle x1="0" y1="0" x2="width" y2="height" color="{bg}"/></draw_ops>',
        f'  <draw_ops name="frame_titlebar"><rectangle x1="left_width" y1="0" x2="width - right_width" y2="title_height" color="{title_bg}"/></draw_ops>',
        f'  <draw_ops name="frame_titlebar_unfocused"><rectangle x1="left_width" y1="0" x2="width - right_width" y2="title_height" color="{t_unf_bg}"/></draw_ops>',
        f'  <draw_ops name="frame_left"><rectangle x1="0" y1="0" x2="left_width" y2="height" color="{border}"/></draw_ops>',
        f'  <draw_ops name="frame_right"><rectangle x1="width - right_width" y1="0" x2="width" y2="height" color="{border}"/></draw_ops>',
        f'  <draw_ops name="frame_bottom"><rectangle x1="0" y1="height - bottom_height" x2="width" y2="height" color="{border}"/></draw_ops>',
        btn("close", close_x, c["wbtn_close_hover_bg"], "#ffffff",
            normal_bg=c["wbtn_close_bg"], normal_sym=c["wbtn_close_fg"]),
        btn("minimize", min_line, btn_hover, accent_fg),
        btn("maximize", max_square, btn_hover, accent_fg),
        btn("menu", menu_lines, btn_hover, accent_fg),
    ]
    return "\n".join(parts)


def _title_piece(color: str) -> str:
    return (
        '    <piece position="title"><draw_ops>'
        f'<title color="{color}" x="(width - title_width) / 2" y="(height - title_height) / 2"/>'
        "</draw_ops></piece>"
    )


def _frame_pieces(spec: ThemeSpec, unfocused: bool = False) -> str:
    c = _colors(spec)
    d = _derived(c)
    titlebar_op = "frame_titlebar_unfocused" if unfocused else "frame_titlebar"
    title_color = d["title_unfocused_fg"] if unfocused else c["title_fg"]
    buttons = []
    for func in ("menu", "minimize", "maximize", "close"):
        for state in ("normal", "prelight", "pressed"):
            buttons.append(f'    <button function="{func}" state="{state}" draw_ops="btn_{func}_{state}"/>')
    return "\n".join(
        [
            '    <piece position="entire_background" draw_ops="frame_entire"/>',
            f'    <piece position="titlebar" draw_ops="{titlebar_op}"/>',
            _title_piece(title_color),
            '    <piece position="left_edge" draw_ops="frame_left"/>',
            '    <piece position="right_edge" draw_ops="frame_right"/>',
            '    <piece position="bottom_edge" draw_ops="frame_bottom"/>',
            *buttons,
        ]
    )


def generate_metacity_xml(spec: ThemeSpec, version: int = 3) -> str:
    date = datetime.date.today().isoformat()
    name = spec.name
    info = f"""  <info>
    <name>{name}</name>
    <author>Cinnamon Theme Studio</author>
    <copyright>(c) Cinnamon Theme Studio</copyright>
    <date>{date}</date>
    <description>Tema dei bordi finestra generato da Cinnamon Theme Studio</description>
  </info>"""
    geometry = _frame_geometry(spec)
    ops = _draw_ops(spec)
    if version == 3:
        body = f"""  <frame_style_set name="normal">
    <frame_style name="normal_focused" geometry="normal">
{_frame_pieces(spec)}
    </frame_style>
    <frame_style name="normal_unfocused" geometry="normal" parent="normal_focused">
{_frame_pieces(spec, unfocused=True)}
    </frame_style>
    <window_frame name="normal" style="normal_focused" focused="yes"/>
    <window_frame name="normal" style="normal_unfocused" focused="no"/>
    <window_frame name="maximized" style="normal_focused" focused="yes"/>
    <window_frame name="maximized" style="normal_unfocused" focused="no"/>
    <window_frame name="shaded" style="normal_focused" focused="yes"/>
    <window_frame name="shaded" style="normal_unfocused" focused="no"/>
    <window_frame name="maximized_and_shaded" style="normal_focused" focused="yes"/>
    <window_frame name="maximized_and_shaded" style="normal_unfocused" focused="no"/>
    <window_frame name="modal_dialog" style="normal_focused" focused="yes"/>
    <window_frame name="modal_dialog" style="normal_unfocused" focused="no"/>
    <window_frame name="utility" style="normal_focused" focused="yes"/>
    <window_frame name="utility" style="normal_unfocused" focused="no"/>
    <window_frame name="menu" style="normal_focused" focused="yes"/>
    <window_frame name="menu" style="normal_unfocused" focused="no"/>
    <window_frame name="border" style="normal_focused" focused="yes"/>
    <window_frame name="border" style="normal_unfocused" focused="no"/>
    <window_frame name="attached_modal_dialog" style="normal_focused" focused="yes"/>
    <window_frame name="attached_modal_dialog" style="normal_unfocused" focused="no"/>
  </frame_style_set>"""
        root_attr = ' version="3.0"'
    else:
        body = f"""  <frame_style name="normal" geometry="normal">
{_frame_pieces(spec)}
  </frame_style>
  <window_frame name="normal" style="normal"/>
  <window_frame name="maximized" style="normal"/>
  <window_frame name="shaded" style="normal"/>
  <window_frame name="maximized_and_shaded" style="normal"/>
  <window_frame name="modal_dialog" style="normal" parent="normal"/>
  <window_frame name="utility" style="normal" parent="normal"/>
  <window_frame name="menu" style="normal"/>
  <window_frame name="border" style="normal"/>
  <window_frame name="attached_modal_dialog" style="normal" parent="normal"/>"""
        root_attr = ""
    return (
        '<?xml version="1.0"?>\n'
        f"<metacity_theme{root_attr}>\n"
        f"{info}\n"
        f"{geometry}\n"
        f"{ops}\n"
        f"{body}\n"
        "</metacity_theme>\n"
    )


def generate_index_theme(spec: ThemeSpec) -> str:
    return (
        "[X-Theme]\n"
        f"Name={spec.name}\n"
        "Comment=Tema generato da Cinnamon Theme Studio\n"
        "Encoding=UTF-8\n"
    )


def build_theme_files(spec: ThemeSpec, base_path: str | None = None, base_rel: str | None = None) -> dict[str, str]:
    return {
        "index.theme": generate_index_theme(spec),
        "cinnamon/cinnamon.css": generate_cinnamon_css(spec, base_path, base_rel),
        "gtk-3.0/gtk.css": generate_gtk_css(spec, base_path, base_rel),
        "metacity-1/metacity-theme-3.xml": generate_metacity_xml(spec, version=3),
        "metacity-1/metacity-theme-1.xml": generate_metacity_xml(spec, version=1),
    }


def generate_shell_css() -> str:
    s = PV_SCOPE
    lines = [
        f"{s} {{ background-color: @theme_bg_color; color: @theme_fg_color; padding: 16px; }}",
        f"{s} .pv-panel {{ background-color: shade(@theme_bg_color, 0.95); color: @theme_fg_color; border-radius: 6px; padding: 4px 8px; }}",
        f"{s} .pv-pbtn {{ background-color: transparent; color: @theme_fg_color; border: none; border-radius: 6px; padding: 4px 10px; }}",
        f"{s} .pv-pbtn:hover, {s} .pv-pbtn.demo-hover {{ background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }}",
        f"{s} .pv-applet, {s} .pv-applet label {{ color: @theme_fg_color; padding: 4px 8px; }}",
        f"{s} .pv-menu {{ background-color: @theme_base_color; color: @theme_fg_color; border: 1px solid shade(@theme_bg_color, 0.75); border-radius: 6px; padding: 4px; }}",
        f"{s} .pv-menu-item, {s} .pv-menu-item label {{ color: @theme_fg_color; border-radius: 6px; padding: 6px 12px; }}",
        f"{s} .pv-menu-item.demo-hover, {s} .pv-menu-item:hover, {s} .pv-menu-item.demo-hover label, {s} .pv-menu-item:hover label {{ background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }}",
        f"{s} .pv-window {{ background-color: @theme_bg_color; color: @theme_fg_color; border: 1px solid shade(@theme_bg_color, 0.75); border-radius: 8px; }}",
        f"{s} .pv-titlebar {{ background-color: shade(@theme_bg_color, 0.9); color: @theme_fg_color; padding: 4px 8px; border-radius: 8px 8px 0 0; }}",
        f"{s} .pv-title {{ color: @theme_fg_color; font-weight: bold; }}",
        f"{s} .pv-wbtn {{ background-color: shade(@theme_bg_color, 1.08); color: @theme_fg_color; border: 1px solid shade(@theme_bg_color, 0.75); border-radius: 6px; padding: 2px 8px; }}",
        f"{s} .pv-wbtn:hover, {s} .pv-wbtn.demo-hover {{ background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }}",
        f"{s} .pv-content {{ padding: 12px; }}",
        f"{s} .pv-swatch {{ border: 1px solid shade(@theme_bg_color, 0.75); border-radius: 4px; min-width: 42px; min-height: 24px; }}",
        "",
    ]
    return "\n".join(lines)
