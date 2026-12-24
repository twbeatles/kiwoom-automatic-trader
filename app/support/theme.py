"""Centralized theme engine for Kiwoom Pro Algo-Trader (P4 theme/a11y).

Tokenized dark/light QSS with WCAG 2.1 AA support:
- palette tokens per theme (single source of truth)
- text/background pairs verified at >= 4.5:1 (see TEXT_CONTRAST_PAIRS)
- 2px focus rings on all interactive widgets
- font scaling via ``ui_font_scale`` (0.85 ~ 1.5)
- screen-reader names via :func:`apply_accessibility_names`

Qt-free: pure string building + duck-typed host access, so unit tests
run without PySide6.

HiDPI notes: font sizes are emitted in ``pt`` (not ``px``) so OS text
scaling applies, and content paddings grow with ``ui_font_scale`` and
``ui_density`` (``compact``/``comfortable``) to keep menu touch targets
usable on high-ratio displays.
"""

from __future__ import annotations

import re

from app.support.ui_scale import DEFAULT_DENSITY, clamp_density

THEME_NAMES = ("dark", "light")

FONT_SCALE_MIN = 0.85
FONT_SCALE_MAX = 1.5
DEFAULT_FONT_SCALE = 1.0

# 1pt = 1/72in; 1px = 1/96in at the CSS reference DPI.
PX_PER_PT = 96.0 / 72.0

# Padding multiplier per density at font scale 1.0. Compact preserves the
# historical metrics; comfortable opens menus/tabs/buttons for HiDPI.
DENSITY_PAD_SCALE = {"compact": 1.0, "comfortable": 1.3}

DARK_TOKENS = {
    "bg": "#0d1117",
    "surface": "#161b22",
    "surface_2": "#21262d",
    "input_bg": "#010409",
    "border": "#30363d",
    "text": "#c9d1d9",
    "text_bright": "#e6edf3",
    "text_muted": "#8b949e",  # 6.15:1 on bg (AA pass, verified)
    "text_disabled": "#9aa4b2",  # 6.03:1 on surface_2 (AA pass; was #484f58 @1.84)
    "accent": "#58a6ff",  # 7.49:1 on bg
    "accent_solid": "#1f6feb",
    "accent_hover": "#2f6fe0",  # 4.70:1 with on_accent
    "accent_pressed": "#1158c7",
    "success": "#3fb950",  # 7.45:1 on bg
    "danger": "#f85149",  # 5.65:1 on bg
    "danger_solid": "#da3633",
    "danger_hover": "#f85149",
    "danger_pressed": "#b62324",
    "warning": "#d29922",
    "warning_dark": "#9a6700",
    # 국내 증권 관례: 상승/수익/매수=빨강, 하락/손실/매도=파랑
    "up": "#f0525f",  # 5.48:1 on bg, 5.01:1 on surface
    "down": "#4a90f0",  # 5.89:1 on bg, 5.39:1 on surface
    "up_solid": "#c9303d",
    "up_solid_hover": "#d6303f",
    "down_solid": "#2866d8",
    "down_solid_hover": "#2f6fe0",
    "accent_soft": "#17283f",
    "up_soft": "#32191f",
    "down_soft": "#14263f",
    "success_soft": "#15291c",
    "warning_soft": "#2e2614",
    "danger_soft": "#351a1c",
    "icon_variant": "dark",
    "on_accent": "#ffffff",  # 4.63:1 on accent_solid
    "on_danger": "#ffffff",  # 4.61:1 on danger_solid
    "focus_ring": "#79c0ff",
    "selection_bg": "#1f6feb",
    "selection_fg": "#ffffff",
    "font_family": "'Pretendard', 'Malgun Gothic', 'Segoe UI', sans-serif",
    "mono_family": "'Consolas', monospace",
}

LIGHT_TOKENS = {
    "bg": "#f8f9fa",
    "surface": "#ffffff",
    "surface_2": "#e9ecef",
    "input_bg": "#ffffff",
    "border": "#ced4da",
    "text": "#212529",  # 14.63:1 on bg
    "text_bright": "#212529",
    "text_muted": "#495057",  # 8.18:1 on white (also used for tabs)
    "text_disabled": "#495057",  # 6.90:1 on surface_2 (AA pass; was #6c757d @3.95)
    "accent": "#0b5ed7",  # 5.84:1 on white (text usages)
    "accent_solid": "#0b5ed7",
    "accent_hover": "#0a53be",
    "accent_pressed": "#094298",
    "success": "#146c43",  # 6.45:1 on white
    "danger": "#b02a37",  # 6.50:1 on white
    "danger_solid": "#b02a37",
    "danger_hover": "#982430",
    "danger_pressed": "#801e28",
    "warning": "#8a5a00",  # 5.93:1 on white
    "warning_dark": "#8a5a00",
    "up": "#c81e3a",  # 5.67:1 on white
    "down": "#2457d6",  # 6.16:1 on white
    "up_solid": "#c81e3a",
    "up_solid_hover": "#ab1930",
    "down_solid": "#2457d6",
    "down_solid_hover": "#1d48b3",
    "accent_soft": "#e3eefc",
    "up_soft": "#fdebee",
    "down_soft": "#e8eefc",
    "success_soft": "#e4f3ea",
    "warning_soft": "#fbf1dc",
    "danger_soft": "#fbe9eb",
    "icon_variant": "light",
    "on_accent": "#ffffff",
    "on_danger": "#ffffff",
    "focus_ring": "#0b5ed7",
    "selection_bg": "#0b5ed7",
    "selection_fg": "#ffffff",
    "font_family": "'Pretendard', 'Malgun Gothic', 'Segoe UI', sans-serif",
    "mono_family": "'Consolas', monospace",
}

TOKENS = {"dark": DARK_TOKENS, "light": LIGHT_TOKENS}

# (foreground, background) text pairs that must stay >= 4.5:1.
_COMMON_CONTRAST_PAIRS = [
    ("text", "bg"),
    ("text", "surface"),
    ("text", "surface_2"),
    ("text_muted", "bg"),
    ("text_muted", "surface"),
    ("text_disabled", "surface_2"),
    ("accent", "bg"),
    ("accent", "accent_soft"),
    ("on_accent", "accent_solid"),
    ("on_accent", "accent_hover"),
    ("on_danger", "danger_solid"),
    ("on_danger", "up_solid"),
    ("on_danger", "up_solid_hover"),
    ("on_accent", "down_solid"),
    ("on_accent", "down_solid_hover"),
    ("up", "bg"),
    ("up", "surface"),
    ("up", "up_soft"),
    ("down", "bg"),
    ("down", "surface"),
    ("down", "down_soft"),
    ("success", "success_soft"),
    ("warning", "warning_soft"),
    ("danger", "danger_soft"),
]
TEXT_CONTRAST_PAIRS = {
    "dark": list(_COMMON_CONTRAST_PAIRS),
    "light": list(_COMMON_CONTRAST_PAIRS),
}

# Base font sizes (px) at scale 1.0; scaled by ui_font_scale.
BASE_FONT_SIZES = {
    "base": 13,
    "widget": 13,
    "small": 12,
    "button": 13,
    "header": 12,
    "title": 15,
    "metric": 16,
    "log": 12,
}

DARK_BASE_FONT_SIZES = dict(BASE_FONT_SIZES)
LIGHT_BASE_FONT_SIZES = dict(BASE_FONT_SIZES)


def clamp_font_scale(value) -> float:
    """Clamp a font-scale value into [FONT_SCALE_MIN, FONT_SCALE_MAX]."""
    try:
        scale = float(value)
    except (TypeError, ValueError):
        return DEFAULT_FONT_SCALE
    return max(FONT_SCALE_MIN, min(FONT_SCALE_MAX, scale))


def scaled_sizes(theme: str, font_scale: float = 1.0) -> dict:
    """Return px font sizes for *theme* scaled by *font_scale*.

    Kept in px design units (96dpi reference); QSS emission converts to
    pt via :func:`px_to_pt` so OS text scaling applies on HiDPI screens.
    """
    base = DARK_BASE_FONT_SIZES if theme == "dark" else LIGHT_BASE_FONT_SIZES
    scale = clamp_font_scale(font_scale)
    return {key: max(9, int(round(px * scale))) for key, px in base.items()}


def px_to_pt(px) -> float:
    """Convert px design units to pt (1pt = 96/72px)."""
    try:
        value = float(px)
    except (TypeError, ValueError):
        value = 14.0
    return max(6.5, round(value / PX_PER_PT, 1))


def layout_scale(font_scale: float = 1.0, density: str = DEFAULT_DENSITY) -> float:
    """Combined padding scale from font scale and density name."""
    return clamp_font_scale(font_scale) * DENSITY_PAD_SCALE.get(
        clamp_density(density), 1.0
    )


def _pad(px: int, scale: float) -> int:
    """Scale a padding/margin px value, keeping a 1px floor."""
    return max(1, int(round(px * scale)))


_FONT_SIZE_PX_RE = re.compile(r"font-size:\s*(\d+(?:\.\d+)?)px")


def _px_fonts_to_pt(qss: str) -> str:
    """Rewrite ``font-size: Npx`` declarations to pt for HiDPI correctness."""

    def _convert(match: "re.Match[str]") -> str:
        return f"font-size: {px_to_pt(float(match.group(1)))}pt"

    return _FONT_SIZE_PX_RE.sub(_convert, qss)


def _relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colors."""
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_theme_contrast(theme: str) -> dict:
    """Return {pair: ratio} for the theme's TEXT_CONTRAST_PAIRS."""
    tokens = TOKENS[theme]
    report = {}
    for fg_key, bg_key in TEXT_CONTRAST_PAIRS[theme]:
        report[f"{fg_key} on {bg_key}"] = round(
            contrast_ratio(tokens[fg_key], tokens[bg_key]), 2
        )
    return report


# Table-cell status colors per theme (rules 7-8: semantic roles, AA on the
# theme's table background). Diagnostics/history tables must use these via
# table_status_color() instead of hardcoded hex so light theme stays
# legible. Profit hues keep the Korean market convention (red = up).
TABLE_STATUS_COLORS = {
    "dark": {
        "error": "#f85149",
        "warning": "#d29922",
        "ok": "#3fb950",
        "muted": "#8b949e",
        "profit_up": DARK_TOKENS["up"],
        "profit_down": DARK_TOKENS["down"],
    },
    "light": {
        "error": "#b02a37",
        "warning": "#8a5a00",
        "ok": "#146c43",
        "muted": "#495057",
        "profit_up": LIGHT_TOKENS["up"],
        "profit_down": LIGHT_TOKENS["down"],
    },
}

TABLE_STATUS_ROLES = ("error", "warning", "ok", "muted", "profit_up", "profit_down")

# Token holding each theme's table background for contrast checks.
TABLE_STATUS_BG_TOKEN = {"dark": "bg", "light": "surface"}


def table_status_color(theme, role):
    """Return the table-cell hex for *role* under *theme*."""
    palette = TABLE_STATUS_COLORS.get(theme, TABLE_STATUS_COLORS["dark"])
    if role in palette:
        return palette[role]
    return TABLE_STATUS_COLORS["dark"].get(role, "#8b949e")


# Log-viewer level colors (single source for _append_log HTML).
# The log shares the page surface, so each theme needs its own palette;
# SystemShellMixin re-renders the buffered lines when the theme changes.
LOG_LEVEL_COLORS = {
    "error": "#f85149",
    "warning": "#d29922",
    "success": "#3fb950",
    "info": "#e6edf3",
    "muted": "#8b949e",
}
LIGHT_LOG_LEVEL_COLORS = {
    "error": "#b02a37",
    "warning": "#8a5a00",
    "success": "#146c43",
    "info": "#212529",
    "muted": "#495057",
}

LOG_LEVELS = ("error", "warning", "success", "info")


def log_level_color(level, theme="dark") -> str:
    """Return the log HTML hex for *level* (unknown -> info)."""
    palette = LIGHT_LOG_LEVEL_COLORS if theme == "light" else LOG_LEVEL_COLORS
    return palette.get(str(level or "").lower(), palette["info"])


def log_timestamp_color(theme="dark") -> str:
    """Return the log timestamp hex (muted)."""
    return log_level_color("muted", theme)


# Theme mode: "auto" follows the OS, "dark"/"light" pin a theme.
# srtgo(ktrain) borrow: Theme.AUTO + darkdetect + colorSchemeChanged
# watcher, re-expressed Qt-free (detection only; Qt wiring lives in
# app/mixins/system_shell.py so unit tests run without PySide6).
UI_THEME_MODES = ("auto", "dark", "light")
DEFAULT_UI_THEME_MODE = "auto"


def clamp_theme_mode(value) -> str:
    """Normalize a theme-mode name; unknown values fall back to auto."""
    text = str(value or "").strip().lower()
    if text in UI_THEME_MODES:
        return text
    return DEFAULT_UI_THEME_MODE


def detect_os_theme():
    """Return "dark"/"light" from the OS, or None when undetectable.

    Qt-free: prefers the optional ``darkdetect`` package (same source
    srtgo uses); never raises.
    """
    try:
        import darkdetect  # type: ignore

        system = darkdetect.theme()
    except Exception:
        return None
    if system == "Dark":
        return "dark"
    if system == "Light":
        return "light"
    return None


def resolve_theme_name(requested) -> str:
    """Resolve "auto"/"dark"/"light" to a concrete "dark"/"light" theme."""
    mode = clamp_theme_mode(requested)
    if mode in ("dark", "light"):
        return mode
    detected = detect_os_theme()
    if detected in ("dark", "light"):
        return detected
    return "dark"


def check_table_status_contrast(theme):
    """Return {role: ratio} of each status color on the table background."""
    bg = TOKENS[theme][TABLE_STATUS_BG_TOKEN[theme]]
    report = {}
    for role in TABLE_STATUS_ROLES:
        report[role] = round(contrast_ratio(TABLE_STATUS_COLORS[theme][role], bg), 2)
    return report


def build_stylesheet(
    theme: str = "dark",
    font_scale: float = 1.0,
    density: str = DEFAULT_DENSITY,
) -> str:
    """Build the full QSS for *theme* with fonts/density scaled."""
    if theme not in TOKENS:
        theme = "dark"
    scale = clamp_font_scale(font_scale)
    density = clamp_density(density)
    t = TOKENS[theme]
    fs = scaled_sizes(theme, scale)
    return _build(theme, t, fs, scale, density)


def _focus_block(selectors: str, ring: str) -> str:
    return f"{selectors} {{\n    border: 2px solid {ring};\n    outline: none;\n}}"


def _build(theme: str, t: dict, fs: dict, font_scale: float, density: str) -> str:
    """One stylesheet for both themes; only the tokens differ."""
    ls = layout_scale(font_scale, density)

    def pad(px: int) -> int:
        return _pad(px, ls)

    icon = f":/ktui/{t['icon_variant']}"
    # 고정 높이 대신 min-height를 줘야 세로 공간이 부족해도 글자가 잘리지 않는다.
    line = max(16, int(round(fs["widget"] * 1.45)))
    focus_inputs = (
        "QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,\n"
        "QPushButton:focus, QTableWidget:focus, QListWidget:focus, QTextEdit:focus,\n"
        "QPlainTextEdit:focus"
    )
    return _px_fonts_to_pt(
        f"""\
/* Kiwoom Pro Algo-Trader v4.5 {theme} theme (tokenized: app/support/theme.py) */
QWidget {{
    color: {t["text"]};
    font-family: {t["font_family"]};
    font-size: {fs["base"]}px;
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_fg"]};
}}
QMainWindow, QDialog, QMessageBox {{ background-color: {t["bg"]}; }}
QScrollArea, QScrollArea > QWidget > QWidget, QStackedWidget {{
    background-color: transparent;
}}
QGroupBox {{
    background-color: {t["surface"]};
    border: 1px solid {t["border"]};
    border-radius: 8px;
    margin-top: {line + pad(8)}px;
    padding: {pad(12)}px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 0px;
    padding: 0px 0px {pad(4)}px 0px;
    background-color: transparent;
    color: {t["text_bright"]};
}}
QGroupBox[section="true"] {{
    background-color: transparent;
    border: none;
    border-radius: 0px;
    padding: 0px;
}}
QFrame#dashboardCard {{
    background-color: {t["surface"]};
    border: 1px solid {t["border"]};
    border-radius: 8px;
}}
QPushButton {{
    background-color: {t["surface_2"]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    color: {t["text"]};
    padding: {pad(6)}px {pad(14)}px;
    min-height: {line}px;
    font-weight: 600;
    font-size: {fs["button"]}px;
}}
QPushButton:hover {{ border-color: {t["text_muted"]}; }}
QPushButton:pressed {{ background-color: {t["border"]}; }}
QPushButton:disabled {{
    background-color: transparent;
    border: 1px dashed {t["border"]};
    color: {t["text_muted"]};
}}
QPushButton:checked {{
    background-color: {t["accent_soft"]};
    border-color: {t["accent"]};
    color: {t["accent"]};
}}
QPushButton[compact="true"] {{
    padding: {pad(4)}px {pad(4)}px;
    font-size: {fs["small"]}px;
}}
QPushButton#startBtn:enabled, QPushButton#orderBtn:enabled,
QPushButton#connectBtn[primary="true"]:enabled {{
    background-color: {t["accent_solid"]};
    border: 1px solid {t["accent_solid"]};
    color: {t["on_accent"]};
}}
QPushButton#startBtn:enabled:hover, QPushButton#orderBtn:enabled:hover,
QPushButton#connectBtn[primary="true"]:enabled:hover {{
    background-color: {t["accent_hover"]};
}}
QPushButton#startBtn:enabled:pressed, QPushButton#orderBtn:enabled:pressed,
QPushButton#connectBtn[primary="true"]:enabled:pressed {{
    background-color: {t["accent_pressed"]};
}}
QPushButton#emergencyBtn:enabled {{
    background-color: {t["danger_soft"]};
    border: 1px solid {t["danger"]};
    color: {t["danger"]};
}}
QPushButton#emergencyBtn:enabled:hover {{
    background-color: {t["danger_solid"]};
    color: {t["on_danger"]};
}}
QPushButton#emergencyBtn:enabled:pressed {{
    background-color: {t["danger_pressed"]};
    color: {t["on_danger"]};
}}
QPushButton#orderBtn[side="buy"]:enabled {{
    background-color: {t["up_solid"]};
    border-color: {t["up_solid"]};
    color: {t["on_danger"]};
}}
QPushButton#orderBtn[side="buy"]:enabled:hover {{
    background-color: {t["up_solid_hover"]};
}}
QPushButton#orderBtn[side="sell"]:enabled {{
    background-color: {t["down_solid"]};
    border-color: {t["down_solid"]};
    color: {t["on_accent"]};
}}
QPushButton#orderBtn[side="sell"]:enabled:hover {{
    background-color: {t["down_solid_hover"]};
}}
QPushButton[side_toggle="buy"]:checked {{
    background-color: {t["up_soft"]};
    border-color: {t["up"]};
    color: {t["up"]};
}}
QPushButton[side_toggle="sell"]:checked {{
    background-color: {t["down_soft"]};
    border-color: {t["down"]};
    color: {t["down"]};
}}
QPushButton[secondary_button="true"] {{
    background-color: {t["surface_2"]};
    color: {t["text"]};
}}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background-color: {t["input_bg"]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    padding: {pad(5)}px {pad(8)}px;
    min-height: {line}px;
    color: {t["text"]};
    font-size: {fs["widget"]}px;
}}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    border-color: {t["text_muted"]};
}}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background-color: {t["surface_2"]};
    color: {t["text_disabled"]};
}}
QSpinBox, QDoubleSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    border: none;
    background: transparent;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-position: top right; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-position: bottom right;
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: {t["surface_2"]};
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url({icon}/up.png);
    width: 12px;
    height: 12px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QComboBox::down-arrow {{
    image: url({icon}/down.png);
    width: 12px;
    height: 12px;
}}
QComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: center right;
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {t["surface"]};
    border: 1px solid {t["border"]};
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_fg"]};
    padding: 4px;
    outline: none;
}}
QLineEdit[invalid="true"], QComboBox[invalid="true"] {{
    border: 2px solid {t["danger"]};
}}
{_focus_block(focus_inputs, t["focus_ring"])}
QTableWidget {{
    background-color: {t[TABLE_STATUS_BG_TOKEN[theme]]};
    alternate-background-color: {t["surface"] if theme == "dark" else t["bg"]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    gridline-color: transparent;
    selection-background-color: {t["accent_soft"]};
    selection-color: {t["text"]};
    outline: none;
}}
QTableWidget::item {{
    padding: {pad(4)}px {pad(8)}px;
    border-bottom: 1px solid {t["surface_2"]};
}}
QTableWidget::item:selected {{ background-color: {t["accent_soft"]}; }}
QTableCornerButton::section {{ background-color: {t["surface"]}; border: none; }}
QHeaderView {{ background-color: {t["surface"]}; border: none; }}
QHeaderView::section {{
    background-color: {t["surface"]};
    padding: {pad(6)}px {pad(8)}px;
    border: none;
    border-bottom: 1px solid {t["border"]};
    color: {t["text_muted"]};
    font-weight: 600;
    font-size: {fs["header"]}px;
}}
QCheckBox {{ spacing: {pad(8)}px; font-size: {fs["widget"]}px; }}
QCheckBox:disabled {{ color: {t["text_muted"]}; }}
QCheckBox::indicator {{
    width: {max(16, pad(16))}px;
    height: {max(16, pad(16))}px;
    border-radius: 4px;
    border: 1px solid {t["text_muted"]};
    background-color: {t["input_bg"]};
}}
QCheckBox::indicator:hover {{ border-color: {t["accent"]}; }}
QCheckBox::indicator:checked {{
    background-color: {t["accent_solid"]};
    border-color: {t["accent_solid"]};
    image: url(:/ktui/check.png);
}}
QCheckBox:focus {{ color: {t["accent"]}; }}
QCheckBox::indicator:focus {{ border: 2px solid {t["focus_ring"]}; }}
QLabel {{ background-color: transparent; font-size: {fs["widget"]}px; }}
QLabel[secondary="true"] {{ color: {t["text_muted"]}; }}
QLabel[hint="true"] {{ color: {t["text_muted"]}; font-size: {fs["small"]}px; }}
QLabel[section="true"] {{
    color: {t["text_bright"]};
    font-weight: 600;
    font-size: {fs["title"]}px;
}}
QLabel[value="true"] {{ font-weight: 600; }}
QLabel[metric="true"] {{
    color: {t["text_bright"]};
    font-weight: 600;
    font-size: {fs["metric"]}px;
}}
QLabel[empty_state="true"] {{ color: {t["text_muted"]}; }}
QLabel[tone="warning"] {{ color: {t["warning"]}; font-weight: 600; }}
QLabel[tone="success"] {{ color: {t["success"]}; }}
QLabel[tone="error"] {{ color: {t["danger"]}; }}
QLabel[profit_state="up"] {{ color: {t["up"]}; font-weight: 600; }}
QLabel[profit_state="down"] {{ color: {t["down"]}; font-weight: 600; }}
QLabel[profit_state="flat"] {{ color: {t["text_bright"]}; font-weight: 600; }}
QLabel[badge] {{
    font-weight: 600;
    font-size: {fs["small"]}px;
    padding: {pad(3)}px {pad(8)}px;
    border-radius: 4px;
    background-color: {t["surface_2"]};
    border: 1px solid {t["border"]};
    color: {t["text_muted"]};
}}
QLabel[badge="connected"], QLabel[badge="active"] {{
    color: {t["success"]};
    background-color: {t["success_soft"]};
    border-color: {t["success"]};
}}
QLabel[badge="connecting"], QLabel[badge="caution"] {{
    color: {t["warning"]};
    background-color: {t["warning_soft"]};
    border-color: {t["warning"]};
}}
QLabel[badge="failed"] {{
    color: {t["danger"]};
    background-color: {t["danger_soft"]};
    border-color: {t["danger"]};
}}
QLabel[badge="live"] {{
    color: {t["on_danger"]};
    background-color: {t["danger_solid"]};
    border-color: {t["danger_solid"]};
}}
QTabWidget::pane {{
    border: none;
    border-top: 1px solid {t["border"]};
    background: transparent;
}}
QTabWidget#workspace_tabs::pane {{ border: none; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    color: {t["text_muted"]};
    padding: {pad(6)}px {pad(14)}px;
    font-weight: 600;
}}
QTabBar::tab:hover {{ color: {t["text"]}; }}
QTabBar::tab:selected {{
    color: {t["accent"]};
    border-bottom: 2px solid {t["accent"]};
}}
QTabBar::tab:focus {{ border: 2px solid {t["focus_ring"]}; }}
QSplitter::handle {{ background-color: transparent; }}
QSplitter::handle:hover {{ background-color: {t["accent"]}; }}
QScrollBar:vertical {{ border: none; background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{
    border: none;
    background: transparent;
    height: 10px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {t["border"]};
    min-height: 32px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::handle:horizontal {{
    background: {t["border"]};
    min-width: 32px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::handle:hover {{ background: {t["text_muted"]}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QDockWidget {{
    font-weight: 600;
    color: {t["text"]};
    titlebar-close-icon: url({icon}/close.png);
    titlebar-normal-icon: url({icon}/float.png);
}}
QDockWidget::title {{
    background-color: {t["surface"]};
    border-bottom: 1px solid {t["border"]};
    padding: {pad(6)}px {pad(12)}px;
}}
QWidget#orderTicket {{ background-color: {t["surface"]}; }}
QToolTip {{
    background-color: {t["surface"]};
    color: {t["text_bright"]};
    border: 1px solid {t["border"]};
    padding: {pad(6)}px {pad(8)}px;
    font-size: {fs["small"]}px;
}}
QMenuBar {{
    background-color: {t["bg"]};
    padding: {pad(2)}px {pad(8)}px;
    border-bottom: 1px solid {t["border"]};
    font-size: {fs["widget"]}px;
}}
QMenuBar::item {{
    background: transparent;
    padding: {pad(5)}px {pad(12)}px;
    border-radius: 4px;
}}
QMenuBar::item:selected {{ background-color: {t["surface_2"]}; }}
QMenu {{
    background-color: {t["surface"]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    padding: {pad(4)}px;
    min-width: {pad(220)}px;
}}
QMenu::item {{
    padding: {pad(7)}px {pad(28)}px {pad(7)}px {pad(16)}px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background-color: {t["accent_solid"]};
    color: {t["on_accent"]};
}}
QMenu::separator {{
    height: 1px;
    background-color: {t["border"]};
    margin: {pad(4)}px {pad(8)}px;
}}
QStatusBar {{
    background-color: {t["bg"]};
    color: {t["text_muted"]};
    border-top: 1px solid {t["border"]};
    font-size: {fs["small"]}px;
}}
QStatusBar::item {{ border: none; }}
QProgressBar {{
    background-color: {t["surface_2"]};
    border-radius: 4px;
    text-align: center;
    font-size: {fs["small"]}px;
}}
QProgressBar::chunk {{ background-color: {t["accent_solid"]}; border-radius: 4px; }}
QListWidget {{
    background-color: {t["surface"]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    padding: {pad(4)}px;
    outline: none;
}}
QListWidget::item {{ padding: {pad(6)}px {pad(10)}px; border-radius: 4px; }}
QListWidget::item:hover {{ background-color: {t["surface_2"]}; }}
QListWidget::item:selected {{
    background-color: {t["accent_soft"]};
    color: {t["text"]};
}}
QFrame#fluentNav {{
    background-color: transparent;
    border: none;
    border-right: 1px solid {t["border"]};
}}
QListWidget#fluentNavList {{ background-color: transparent; border: none; padding: 0; }}
QListWidget#fluentNavList::item {{
    padding: {pad(4)}px {pad(10)}px;
    margin: 1px 0;
    border-radius: 6px;
    color: {t["text_muted"]};
    font-weight: 600;
}}
QListWidget#fluentNavList::item:hover {{
    background-color: {t["surface_2"]};
    color: {t["text"]};
}}
QListWidget#fluentNavList::item:selected {{
    background-color: {t["accent_soft"]};
    color: {t["accent"]};
}}
QMessageBox QPushButton {{ min-width: {pad(80)}px; }}
QFrame[infobar] {{
    background-color: {t["surface"]};
    border: 1px solid {t["accent"]};
    border-radius: 6px;
}}
QFrame[infobar="success"] {{
    background-color: {t["success_soft"]};
    border-color: {t["success"]};
}}
QFrame[infobar="warning"] {{
    background-color: {t["warning_soft"]};
    border-color: {t["warning"]};
}}
QFrame[infobar="error"] {{
    background-color: {t["danger_soft"]};
    border-color: {t["danger"]};
}}
QTextEdit, QPlainTextEdit {{
    background-color: {t[TABLE_STATUS_BG_TOKEN[theme]]};
    border: 1px solid {t["border"]};
    border-radius: 6px;
    padding: {pad(4)}px;
    font-size: {fs["log"]}px;
}}
"""
    )


# Legacy single-scale stylesheets (import compat; scale 1.0).
DARK_STYLESHEET = build_stylesheet("dark", 1.0)
LIGHT_STYLESHEET = build_stylesheet("light", 1.0)


# (widget attr, accessible name, accessible description)
ACCESSIBLE_CONTROLS: tuple = (
    ("btn_connect", "API 연결 버튼", "키움 REST API에 연결하거나 해제합니다"),
    ("btn_start", "자동매매 시작 버튼", "선택된 설정으로 자동매매를 시작합니다"),
    ("btn_stop", "자동매매 중지 버튼", "실행 중인 자동매매를 중지합니다"),
    ("btn_emergency", "긴급 청산 버튼", "보유 종목 전체를 즉시 시장가 청산합니다"),
    ("combo_acc", "계좌 선택", "매매에 사용할 계좌번호를 선택합니다"),
    ("input_codes", "종목코드 입력", "매매 대상 종목코드를 쉼표로 구분해 입력합니다"),
    ("btn_search", "종목 검색 버튼", "종목 검색 대화상자를 엽니다"),
    ("btn_manual_order", "수동 주문 버튼", "수동 주문 대화상자를 엽니다"),
    ("combo_strategy_pack", "전략팩 선택", "자동매매에 사용할 전략을 선택합니다"),
    ("btn_backtest", "백테스트 실행 버튼", "선택한 구간으로 백테스트를 실행합니다"),
)


def current_settings(host) -> tuple:
    """Return (theme, font_scale) from a duck-typed host."""
    theme, scale, _ = current_ui_settings(host)
    return theme, scale


def current_ui_settings(host) -> tuple:
    """Return (theme, font_scale, density) from a duck-typed host."""
    theme = getattr(host, "current_theme", "dark")
    if theme not in TOKENS:
        theme = "dark"
    try:
        from config import Config as _Config  # local import: avoid cycle

        default_scale = getattr(_Config, "DEFAULT_UI_FONT_SCALE", DEFAULT_FONT_SCALE)
        default_density = getattr(_Config, "DEFAULT_UI_DENSITY", DEFAULT_DENSITY)
    except Exception:
        default_scale = DEFAULT_FONT_SCALE
        default_density = DEFAULT_DENSITY
    scale = clamp_font_scale(getattr(host, "ui_font_scale", default_scale))
    density = clamp_density(getattr(host, "ui_density", default_density))
    return theme, scale, density


def apply_theme(host, theme=None, font_scale=None, density=None) -> str:
    """Apply a tokenized stylesheet to *host*; return the theme name."""
    current_theme, current_scale, current_density = current_ui_settings(host)
    if theme is None:
        theme = current_theme
    if theme not in TOKENS:
        theme = "dark"
    scale = clamp_font_scale(current_scale if font_scale is None else font_scale)
    density = clamp_density(current_density if density is None else density)
    host.current_theme = theme
    host.ui_font_scale = scale
    host.ui_density = density
    setter = getattr(host, "setStyleSheet", None)
    if callable(setter):
        setter(build_stylesheet(theme, scale, density))
    # QSS가 닿지 않는 곳(셀 전경색, 직접 그린 차트, 로그 HTML)도 함께 바꾼다.
    hook = getattr(host, "_on_theme_applied", None)
    if callable(hook):
        hook(theme)
    return theme


def set_ui_font_scale(host, scale) -> float:
    """Set font scale on *host* and re-apply the current theme."""
    clamped = clamp_font_scale(scale)
    theme, _, density = current_ui_settings(host)
    apply_theme(host, theme, clamped, density)
    return clamped


def set_ui_density(host, density) -> str:
    """Set menu/content density on *host* and re-apply the current theme."""
    theme, scale, _ = current_ui_settings(host)
    normalized = clamp_density(density)
    apply_theme(host, theme, scale, normalized)
    return normalized


def apply_accessibility_names(host) -> int:
    """Set screen-reader names on key controls; return count applied."""
    applied = 0
    for attr, name, desc in ACCESSIBLE_CONTROLS:
        widget = getattr(host, attr, None)
        if widget is None:
            continue
        set_name = getattr(widget, "setAccessibleName", None)
        if callable(set_name):
            try:
                set_name(name)
            except Exception:
                continue
        set_desc = getattr(widget, "setAccessibleDescription", None)
        if callable(set_desc):
            try:
                set_desc(desc)
            except Exception:
                pass
        applied += 1
    return applied
