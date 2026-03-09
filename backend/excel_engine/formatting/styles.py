"""
excel_engine.formatting.styles
================================
openpyxl NamedStyle objects and number format strings for the Excel workbook.

Color conventions (EXCEL_SPEC.md):
    BLUE_INPUT     #0000FF  (0,0,255)     -- hardcoded user inputs
    BLACK          #000000  (0,0,0)       -- formula / calculated cells
    GREEN_LINK     #008000  (0,128,0)     -- cross-sheet formula links
    RED_WARNING    #FF0000  (255,0,0)     -- warnings, errors
    YELLOW_FILL    #FFFF00  (255,255,0)   -- key assumption cells
    NAVY           #1F497D  (31,73,125)   -- section headers, cover bg
    WHITE          #FFFFFF  (255,255,255) -- text on dark backgrounds
    GREY_ROW_SHADE #F2F2F2  (242,242,242) -- alternating row shading

Named styles (8 total):
    input_cell      Calibri 10pt, blue text, no fill
    formula_cell    Calibri 10pt, black text, no fill
    link_cell       Calibri 10pt, green text, no fill
    header_cell     Calibri 12pt bold, navy bg, white text, centred
    section_header  Calibri 12pt bold, navy bg, white text, left-aligned
    total_row       Calibri 10pt bold, black text, thick top border
    warning_cell    Calibri 10pt bold, red text, no fill
    assumption_cell Calibri 10pt, blue text, yellow fill

Number format strings (EXCEL_SPEC.md):
    CURRENCY_THOUSANDS  '$#,##0;($#,##0);"-"'
    CURRENCY_MILLIONS   '$#,##0.0;($#,##0.0);"-"'
    PERCENTAGE          '0.0%;(0.0%);"-"'
    IRR_FORMAT          '0.00%;(0.00%);"-"'
    MULTIPLE_FORMAT     '0.00"x";(0.00"x");"-"'
    INTEGER_FORMAT      '#,##0;(#,##0);"-"'
    SF_FORMAT           '#,##0" SF";(#,##0" SF");"-"'
    DATE_FORMAT         'MM/DD/YYYY'

Primary API:
    register_styles(wb)          -- call once per workbook before building tabs
    apply_named_style(cell, name, number_format)  -- apply a named style + optional fmt
    style_input / style_formula / style_link / ... -- direct-apply helpers
"""

from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, NamedStyle, PatternFill, Side


# ── Color hex codes (EXCEL_SPEC.md, RGB exact) ───────────────────────────────
NAVY            = "1F497D"    # RGB(31, 73, 125)  — headers, cover, tab colors
WHITE           = "FFFFFF"    # RGB(255,255,255)
BLACK           = "000000"    # RGB(0,  0,   0)
BLUE_INPUT      = "0000FF"    # RGB(0,  0, 255)  — user input cells
GREEN_LINK      = "008000"    # RGB(0,128,   0)  — cross-sheet links
RED_WARNING     = "FF0000"    # RGB(255,0,   0)  — warnings / errors
YELLOW_FILL     = "FFFF00"    # RGB(255,255,  0) — key assumptions
GREY_ROW_SHADE  = "F2F2F2"    # RGB(242,242,242) — alternating row shade


# ── Number format strings (EXCEL_SPEC.md, verbatim) ─────────────────────────
CURRENCY_THOUSANDS = '$#,##0;($#,##0);"-"'
CURRENCY_MILLIONS  = '$#,##0.0;($#,##0.0);"-"'
PERCENTAGE         = '0.0%;(0.0%);"-"'
IRR_FORMAT         = '0.00%;(0.00%);"-"'
MULTIPLE_FORMAT    = '0.00"x";(0.00"x");"-"'
INTEGER_FORMAT     = '#,##0;(#,##0);"-"'
SF_FORMAT          = '#,##0" SF";(#,##0" SF");"-"'
DATE_FORMAT        = "MM/DD/YYYY"


# ── Internal primitive builders ───────────────────────────────────────────────

def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)

def _font(size: int = 10, bold: bool = False, color: str = BLACK) -> Font:
    return Font(name="Calibri", size=size, bold=bold, color=color)

def _align(h: str = "left", v: str = "center", wrap: bool = False) -> Alignment:
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

def _thick_top_border() -> Border:
    return Border(top=Side(style="medium"))

def _thin_bottom_border() -> Border:
    return Border(bottom=Side(style="thin"))


# ── Named style registration ──────────────────────────────────────────────────

def register_styles(wb) -> None:
    """
    Register all 8 named styles on the workbook.
    Safe to call multiple times — skips styles already registered.
    Must be called before any tab builder assigns cell.style = "...".
    """
    _DEFS = [
        # (name,           font,                              fill,              alignment,        border)
        ("input_cell",     _font(10, color=BLUE_INPUT),       None,              _align(),         None),
        ("formula_cell",   _font(10, color=BLACK),            None,              _align(),         None),
        ("link_cell",      _font(10, color=GREEN_LINK),       None,              _align(),         None),
        ("header_cell",    _font(12, bold=True, color=WHITE), _fill(NAVY),       _align(h="center"), None),
        ("section_header", _font(12, bold=True, color=WHITE), _fill(NAVY),       _align(),         None),
        ("total_row",      _font(10, bold=True, color=BLACK), None,              _align(),         _thick_top_border()),
        ("warning_cell",   _font(10, bold=True, color=RED_WARNING), None,        _align(),         None),
        ("assumption_cell",_font(10, color=BLUE_INPUT),       _fill(YELLOW_FILL),_align(),         None),
    ]
    for name, font, fill, alignment, border in _DEFS:
        s           = NamedStyle(name=name)
        s.font      = font
        s.alignment = alignment
        if fill:
            s.fill = fill
        if border:
            s.border = border
        try:
            wb.add_named_style(s)
        except ValueError:
            pass   # already registered


# ── apply_named_style ─────────────────────────────────────────────────────────

def apply_named_style(cell, style_name: str, number_format: str = None) -> None:
    """
    Apply a registered named style to a cell, then optionally set number_format.
    number_format must be set AFTER the named style to avoid being overwritten.
    """
    cell.style = style_name
    if number_format:
        cell.number_format = number_format


# ── Direct style-application functions ───────────────────────────────────────
# These set Font/Fill/Border/Alignment directly — preferred when number_format
# varies per cell (avoids the named-style override issue).

def style_input(cell, number_format: str = None) -> None:
    """Blue text (0,0,255) — hardcoded user input."""
    cell.font      = _font(10, color=BLUE_INPUT)
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_formula(cell, number_format: str = None) -> None:
    """Black text — formula / calculated value."""
    cell.font      = _font(10, color=BLACK)
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_link(cell, number_format: str = None) -> None:
    """Green text (0,128,0) — cross-sheet formula link."""
    cell.font      = _font(10, color=GREEN_LINK)
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_warning(cell, number_format: str = None) -> None:
    """Red bold text (255,0,0) — warning or error."""
    cell.font      = _font(10, bold=True, color=RED_WARNING)
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_assumption(cell, number_format: str = None) -> None:
    """Blue text + yellow fill (255,255,0) — key assumption requiring review."""
    cell.font      = _font(10, color=BLUE_INPUT)
    cell.fill      = _fill(YELLOW_FILL)
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_section_header(cell) -> None:
    """Navy fill + white bold 12pt, left-aligned — section divider rows."""
    cell.font      = _font(12, bold=True, color=WHITE)
    cell.fill      = _fill(NAVY)
    cell.alignment = _align()


def style_column_header(cell) -> None:
    """Navy fill + white bold 12pt, centred — column label rows."""
    cell.font      = _font(12, bold=True, color=WHITE)
    cell.fill      = _fill(NAVY)
    cell.alignment = _align(h="center")


def style_total(cell, number_format: str = None) -> None:
    """Bold black + thick top border (medium) — totals rows."""
    cell.font      = _font(10, bold=True, color=BLACK)
    cell.border    = _thick_top_border()
    cell.alignment = _align()
    if number_format:
        cell.number_format = number_format


def style_cover_title(cell) -> None:
    """White 20pt bold on navy — cover sheet project name."""
    cell.font      = Font(name="Calibri", size=20, bold=True, color=WHITE)
    cell.fill      = _fill(NAVY)
    cell.alignment = _align(h="left", v="center")


def style_cover_body(cell, size: int = 10, bold: bool = False) -> None:
    """White text on navy — cover sheet body rows."""
    cell.font      = _font(size, bold=bold, color=WHITE)
    cell.fill      = _fill(NAVY)
    cell.alignment = _align()


# ── Style name → direct function mapping ────────────────────────────────────
# Used by apply_data_row when style is passed as a string name.

STYLE_FN_MAP: dict = {
    "input_cell":     style_input,
    "formula_cell":   style_formula,
    "link_cell":      style_link,
    "header_cell":    style_column_header,
    "section_header": style_section_header,
    "total_row":      style_total,
    "warning_cell":   style_warning,
    "assumption_cell":style_assumption,
}
