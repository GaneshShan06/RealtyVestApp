"""
excel_engine.formatting.templates
====================================
Reusable layout helpers for all worksheet builders.

Public functions:
    apply_section_header(ws, row, text, col_span, start_col="A")
    apply_data_row(ws, row, label, values, style="formula_cell", number_format=None, ...)
    apply_total_row(ws, row, label, values, number_format=None, ...)
    apply_spacer_row(ws, row)
    apply_alternating_shading(ws, start_row, end_row, start_col, end_col)
    freeze_panes(ws, freeze_cell="E8")
    set_print_setup(ws)
    set_column_widths(ws, label_width=35, data_width=12)
    write_month_headers(ws, row, model_start_date, total_months, start_col=5)
    fill_row_navy(ws, row, n_cols, start_col="A")
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openpyxl.styles import PatternFill
from openpyxl.utils import column_index_from_string, get_column_letter

from excel_engine.formatting.styles import (
    GREY_ROW_SHADE,
    NAVY,
    STYLE_FN_MAP,
    _fill,
    _font,
    _thick_top_border,
    style_column_header,
    style_formula,
    style_section_header,
    style_total,
)

if TYPE_CHECKING:
    from datetime import date
    from openpyxl.worksheet.worksheet import Worksheet


# ── Section header ────────────────────────────────────────────────────────────

def apply_section_header(
    ws: "Worksheet",
    row: int,
    text: str,
    col_span: int,
    start_col: str = "A",
) -> None:
    """
    Write a navy/white bold section header, merged across col_span columns.
    All cells in the span are filled navy so the merge looks solid.
    Row height is set to 20pt.
    """
    start_idx = column_index_from_string(start_col)
    end_col   = get_column_letter(start_idx + col_span - 1)

    # Fill every cell in the span first (solid navy background)
    for c in range(start_idx, start_idx + col_span):
        style_section_header(ws.cell(row=row, column=c))

    # Write label and merge
    cell = ws.cell(row=row, column=start_idx, value=text)
    style_section_header(cell)
    if col_span > 1:
        ws.merge_cells(f"{start_col}{row}:{end_col}{row}")

    ws.row_dimensions[row].height = 20


# ── Data rows ─────────────────────────────────────────────────────────────────

def apply_data_row(
    ws: "Worksheet",
    row: int,
    label: str,
    values: list,
    style: str = "formula_cell",
    number_format: str = None,
    label_col: str = "B",
    value_start_col: str = "E",
    units: str = None,
) -> None:
    """
    Write a standard data row:
        label_col       -> row label (black 10pt, no number format)
        col C           -> optional units string in grey 9pt (if units provided)
        value_start_col -> values styled with the named style + number_format

    style: named style string key from STYLE_FN_MAP (e.g. "formula_cell",
           "input_cell", "link_cell", "total_row", "warning_cell",
           "assumption_cell").  Defaults to "formula_cell".
    """
    sf = STYLE_FN_MAP.get(style, style_formula)

    # Label
    lbl_cell       = ws[f"{label_col}{row}"]
    lbl_cell.value = label
    lbl_cell.font  = _font(10)

    # Units (col C)
    if units:
        u_cell       = ws[f"C{row}"]
        u_cell.value = units
        u_cell.font  = _font(9, color="808080")

    # Values
    start_idx = column_index_from_string(value_start_col)
    for i, val in enumerate(values):
        cell = ws.cell(row=row, column=start_idx + i, value=val)
        if number_format:
            sf(cell, number_format)
        else:
            sf(cell)

    ws.row_dimensions[row].height = 15


def apply_total_row(
    ws: "Worksheet",
    row: int,
    label: str,
    values: list,
    number_format: str = None,
    label_col: str = "B",
    value_start_col: str = "E",
) -> None:
    """
    Bold black row with thick top border — totals.
    Label cell also gets bold + thick top border.
    """
    lbl_cell        = ws[f"{label_col}{row}"]
    lbl_cell.value  = label
    lbl_cell.font   = _font(10, bold=True)
    lbl_cell.border = _thick_top_border()

    start_idx = column_index_from_string(value_start_col)
    for i, val in enumerate(values):
        cell = ws.cell(row=row, column=start_idx + i, value=val)
        style_total(cell, number_format)

    ws.row_dimensions[row].height = 15


def apply_spacer_row(ws: "Worksheet", row: int) -> None:
    """Invisible spacer row — 6pt high."""
    ws.row_dimensions[row].height = 6


# ── Row shading ───────────────────────────────────────────────────────────────

def apply_alternating_shading(
    ws: "Worksheet",
    start_row: int,
    end_row: int,
    start_col: str,
    end_col: str,
) -> None:
    """
    Apply light grey fill (#F2F2F2) to even-numbered rows in the given range.
    Odd rows stay white (default). Skips cells that already have a navy fill
    (section headers) so they are not overwritten.
    """
    grey_fill = PatternFill("solid", fgColor=GREY_ROW_SHADE)

    start_idx = column_index_from_string(start_col)
    end_idx   = column_index_from_string(end_col)

    for r in range(start_row, end_row + 1):
        if r % 2 == 0:
            for c in range(start_idx, end_idx + 1):
                cell = ws.cell(row=r, column=c)
                # Don't overwrite section headers (navy fill)
                existing = cell.fill
                if existing.patternType == "solid" and existing.fgColor.rgb[-6:].upper() == NAVY.upper():
                    continue
                cell.fill = grey_fill


# ── Panes and print setup ─────────────────────────────────────────────────────

def freeze_panes(ws: "Worksheet", freeze_cell: str = "E8") -> None:
    """Freeze rows and columns so headers stay visible while scrolling."""
    ws.freeze_panes = freeze_cell


def set_print_setup(ws: "Worksheet") -> None:
    """Landscape, fit to 1 page wide, repeat rows 1-7 as header on every page."""
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0       # unlimited height
    try:
        ws.print_title_rows = "1:7"
    except Exception:
        pass


def set_column_widths(
    ws: "Worksheet",
    label_width: float = 35,
    data_width: float  = 12,
) -> None:
    """
    Standard widths for cash-flow tabs:
        Col A (section flag): 4
        Col B (row label):    label_width  (default 35)
        Col C (units):        8
        Col D (totals):       data_width   (default 12)
        Col E+ (months):      set separately via write_month_headers
    """
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = label_width
    ws.column_dimensions["C"].width = 8
    ws.column_dimensions["D"].width = data_width


# ── Month headers ─────────────────────────────────────────────────────────────

def write_month_headers(
    ws: "Worksheet",
    row: int,
    model_start_date: "date",
    total_months: int,
    start_col: int = 5,   # column E
) -> None:
    """
    Write "Jan-25", "Feb-25", ... across the month columns.
    Each cell gets the column_header style (navy, white bold, centred).
    Column width is set to 10 for each month column.
    """
    from excel_engine.utils.date_utils import generate_month_labels

    labels = generate_month_labels(model_start_date, total_months)
    for i, label in enumerate(labels):
        col  = start_col + i
        cell = ws.cell(row=row, column=col, value=label)
        style_column_header(cell)
        ws.column_dimensions[get_column_letter(col)].width = 10

    ws.row_dimensions[row].height = 20


# ── Utility ───────────────────────────────────────────────────────────────────

def fill_row_navy(
    ws: "Worksheet",
    row: int,
    n_cols: int,
    start_col: str = "A",
) -> None:
    """Fill n_cols cells in a row with solid navy (used for Cover/Dashboard)."""
    start_idx = column_index_from_string(start_col)
    for c in range(start_idx, start_idx + n_cols):
        cell      = ws.cell(row=row, column=c)
        cell.fill = _fill(NAVY)
    ws.row_dimensions[row].height = 15
