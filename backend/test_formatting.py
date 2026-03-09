"""
test_formatting.py
==================
Visual smoke test for formatting/styles.py and formatting/templates.py.

Creates test_formatting.xlsx with two sheets:
  1. "Styles"    -- every named style + number format demonstrated
  2. "Templates" -- every template helper demonstrated in a realistic layout

Run from backend/:
    python test_formatting.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment

from excel_engine.formatting.styles import (
    CURRENCY_MILLIONS,
    CURRENCY_THOUSANDS,
    DATE_FORMAT,
    INTEGER_FORMAT,
    IRR_FORMAT,
    MULTIPLE_FORMAT,
    PERCENTAGE,
    SF_FORMAT,
    apply_named_style,
    register_styles,
    style_assumption,
    style_column_header,
    style_cover_body,
    style_cover_title,
    style_formula,
    style_input,
    style_link,
    style_section_header,
    style_total,
    style_warning,
)
from excel_engine.formatting.templates import (
    apply_alternating_shading,
    apply_data_row,
    apply_section_header,
    apply_spacer_row,
    apply_total_row,
    freeze_panes,
    set_column_widths,
    set_print_setup,
)


# ── Sheet 1: Styles ───────────────────────────────────────────────────────────

def build_styles_sheet(wb):
    ws = wb.create_sheet("Styles")
    ws.sheet_view.showGridLines = False

    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 20
    ws.column_dimensions["F"].width = 30

    # Title row
    ws.row_dimensions[1].height = 28
    title = ws.cell(row=1, column=2, value="Formatting Styles Visual Test")
    style_cover_title(title)
    from excel_engine.formatting.styles import _fill, NAVY
    for c in range(1, 8):
        ws.cell(row=1, column=c).fill = _fill(NAVY)
    ws.merge_cells("B1:F1")

    # Subtitle
    ws.row_dimensions[2].height = 16
    sub = ws.cell(row=2, column=2, value="styles.py -- all 8 named styles + 8 number formats")
    style_cover_body(sub, size=9)
    for c in range(1, 8):
        ws.cell(row=2, column=c).fill = _fill(NAVY)
    ws.merge_cells("B2:F2")

    # Header row for the table
    ws.row_dimensions[4].height = 20
    for col, hdr in enumerate(["Style Name", "Sample Value", "Number Format", "Format Applied"], start=2):
        cell = ws.cell(row=4, column=col, value=hdr)
        style_column_header(cell)

    # ── Named styles via direct functions ─────────────────────────────────────
    rows = [
        # (row, label, value, style_fn, number_format, description)
        (5,  "input_cell",      12500000,    style_input,          CURRENCY_THOUSANDS,  "Blue text, user input"),
        (6,  "formula_cell",    0.0825,      style_formula,        PERCENTAGE,           "Black text, formula"),
        (7,  "link_cell",       2500000,     style_link,           CURRENCY_THOUSANDS,  "Green text, cross-sheet link"),
        (8,  "warning_cell",    "CHECK",     style_warning,        None,                 "Red bold, warning"),
        (9,  "assumption_cell", 0.20,        style_assumption,     PERCENTAGE,           "Blue text + yellow fill"),
        (10, "section_header",  "SECTION",   style_section_header, None,                 "Navy bg, white bold"),
        (11, "column_header",   "Jan-25",    style_column_header,  None,                 "Navy bg, white bold, centred"),
        (12, "total_row",       45000000,    style_total,          CURRENCY_THOUSANDS,  "Bold black, thick top border"),
    ]

    for row, lbl, val, fn, fmt, desc in rows:
        ws.row_dimensions[row].height = 18

        # Style name label
        lbl_cell       = ws.cell(row=row, column=2, value=lbl)
        lbl_cell.font  = __import__("openpyxl").styles.Font(name="Calibri", size=10)

        # Sample value with style
        sample = ws.cell(row=row, column=3, value=val)
        if fmt:
            fn(sample, fmt)
        else:
            fn(sample)

        # Number format string
        fmt_cell       = ws.cell(row=row, column=4, value=fmt or "(none)")
        fmt_cell.font  = __import__("openpyxl").styles.Font(name="Courier New", size=9, color="404040")

        # Description
        desc_cell       = ws.cell(row=row, column=5, value=desc)
        desc_cell.font  = __import__("openpyxl").styles.Font(name="Calibri", size=10, color="404040")

    # ── Number formats section ────────────────────────────────────────────────
    ws.row_dimensions[14].height = 20
    hdr = ws.cell(row=14, column=2, value="Number Format Strings")
    style_section_header(hdr)
    for c in range(2, 7):
        style_section_header(ws.cell(row=14, column=c))
    ws.merge_cells("B14:F14")

    ws.row_dimensions[15].height = 18
    for col, h in enumerate(["Constant", "Format String", "Raw Value", "Displayed As"], start=2):
        hdr = ws.cell(row=15, column=col, value=h)
        style_column_header(hdr)

    fmt_rows = [
        (16, "CURRENCY_THOUSANDS", CURRENCY_THOUSANDS, 12500000),
        (17, "CURRENCY_MILLIONS",  CURRENCY_MILLIONS,  12500000),
        (18, "PERCENTAGE",         PERCENTAGE,         0.0825),
        (19, "IRR_FORMAT",         IRR_FORMAT,         0.2341),
        (20, "MULTIPLE_FORMAT",    MULTIPLE_FORMAT,    3.24),
        (21, "INTEGER_FORMAT",     INTEGER_FORMAT,     12500),
        (22, "SF_FORMAT",          SF_FORMAT,          180000),
        (23, "DATE_FORMAT",        DATE_FORMAT,        date.today()),
    ]

    for row, const_name, fmt_str, raw in fmt_rows:
        ws.row_dimensions[row].height = 18
        ws.cell(row=row, column=2, value=const_name).font = __import__("openpyxl").styles.Font(name="Calibri", size=10)
        ws.cell(row=row, column=3, value=fmt_str).font    = __import__("openpyxl").styles.Font(name="Courier New", size=9, color="404040")
        ws.cell(row=row, column=4, value=raw).font        = __import__("openpyxl").styles.Font(name="Calibri", size=10)

        # Formatted sample
        formatted = ws.cell(row=row, column=5, value=raw)
        style_formula(formatted, fmt_str)

    # Named styles via apply_named_style (section)
    ws.row_dimensions[25].height = 20
    hdr2 = ws.cell(row=25, column=2, value="Named Styles via apply_named_style()")
    style_section_header(hdr2)
    for c in range(2, 7):
        style_section_header(ws.cell(row=25, column=c))
    ws.merge_cells("B25:F25")

    ws.row_dimensions[26].height = 18
    for col, h in enumerate(["Named Style", "Value", "number_format arg"], start=2):
        style_column_header(ws.cell(row=26, column=col, value=h))

    ns_rows = [
        (27, "input_cell",      750000,  CURRENCY_THOUSANDS),
        (28, "formula_cell",    0.155,   IRR_FORMAT),
        (29, "link_cell",       1.85,    MULTIPLE_FORMAT),
        (30, "total_row",       5000000, CURRENCY_THOUSANDS),
        (31, "warning_cell",    "ERROR", None),
        (32, "assumption_cell", 0.08,    PERCENTAGE),
    ]
    for row, style_name, val, fmt in ns_rows:
        ws.row_dimensions[row].height = 18
        ws.cell(row=row, column=2, value=style_name).font = __import__("openpyxl").styles.Font(name="Calibri", size=10)
        cell = ws.cell(row=row, column=3, value=val)
        apply_named_style(cell, style_name, fmt)
        ws.cell(row=row, column=4, value=fmt or "(none)").font = __import__("openpyxl").styles.Font(name="Courier New", size=9, color="404040")


# ── Sheet 2: Templates ────────────────────────────────────────────────────────

def build_templates_sheet(wb):
    ws = wb.create_sheet("Templates")

    set_column_widths(ws)
    ws.sheet_view.showGridLines = False

    # Simulate a realistic cash-flow layout

    # ── Rows 1-3: Tab header ──────────────────────────────────────────────────
    from excel_engine.formatting.styles import _fill, _font, NAVY, WHITE
    for r in range(1, 4):
        for c in range(1, 14):
            ws.cell(row=r, column=c).fill = _fill(NAVY)

    ws.row_dimensions[1].height = 8
    ws.row_dimensions[2].height = 28

    title = ws.cell(row=2, column=2, value="Project Cash Flow Summary")
    title.font      = _font(14, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B2:M2")

    ws.row_dimensions[3].height = 8

    # ── Row 4: Column headers ─────────────────────────────────────────────────
    ws.row_dimensions[4].height = 20
    for col, hdr in enumerate(["Row Label", "Units", "Total", "Jan-25", "Feb-25", "Mar-25",
                                "Apr-25", "May-25", "Jun-25"], start=2):
        cell = ws.cell(row=4, column=col, value=hdr)
        style_column_header(cell)

    # ── Row 5-6: Section header + spacer ─────────────────────────────────────
    apply_spacer_row(ws, 5)
    apply_section_header(ws, 6, "REVENUE", col_span=10, start_col="B")

    # ── Data rows ─────────────────────────────────────────────────────────────
    rev_values = [500, 500, 750, 750, 1000, 1000]

    apply_data_row(ws, 7,  "Condo Sales Revenue",     rev_values,
                   style="formula_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E", units="$000s")

    apply_data_row(ws, 8,  "Deposit Revenue (pre-sale)", rev_values,
                   style="input_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 9,  "Parking Revenue",         [25]*6,
                   style="link_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 10, "Sales Tax Warning",        [0]*6,
                   style="warning_cell",
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 11, "Cap Rate Assumption",      [0.045]*6,
                   style="assumption_cell", number_format=PERCENTAGE,
                   label_col="B", value_start_col="E")

    apply_total_row(ws, 12, "Total Revenue",           [v + 25 for v in rev_values],
                    number_format=CURRENCY_THOUSANDS,
                    label_col="B", value_start_col="E")

    # ── Spacer + costs section ────────────────────────────────────────────────
    apply_spacer_row(ws, 13)
    apply_section_header(ws, 14, "COSTS", col_span=10, start_col="B")

    apply_data_row(ws, 15, "Hard Construction Costs",  [800]*6,
                   style="formula_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E", units="$000s")

    apply_data_row(ws, 16, "Soft Costs",               [120]*6,
                   style="formula_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 17, "Land Cost",                [200, 0, 0, 0, 0, 0],
                   style="input_cell", number_format=CURRENCY_THOUSANDS,
                   label_col="B", value_start_col="E")

    apply_total_row(ws, 18, "Total Costs",             [1120, 920, 920, 920, 920, 920],
                    number_format=CURRENCY_THOUSANDS,
                    label_col="B", value_start_col="E")

    # ── Spacer + returns section ──────────────────────────────────────────────
    apply_spacer_row(ws, 19)
    apply_section_header(ws, 20, "RETURNS", col_span=10, start_col="B")

    apply_data_row(ws, 21, "Unlevered IRR",            [0.1841, 0.1841, 0.1841, 0.1841, 0.1841, 0.1841],
                   style="formula_cell", number_format=IRR_FORMAT,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 22, "Equity Multiple",          [3.24, 3.24, 3.24, 3.24, 3.24, 3.24],
                   style="formula_cell", number_format=MULTIPLE_FORMAT,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 23, "GFA",                      [180000]*6,
                   style="formula_cell", number_format=SF_FORMAT,
                   label_col="B", value_start_col="E")

    apply_data_row(ws, 24, "Unit Count",               [200]*6,
                   style="input_cell", number_format=INTEGER_FORMAT,
                   label_col="B", value_start_col="E", units="units")

    # ── Alternating shading (rows 7-24, cols B-N) ─────────────────────────────
    apply_alternating_shading(ws, start_row=7, end_row=24, start_col="B", end_col="K")

    # ── Freeze panes + print setup ────────────────────────────────────────────
    freeze_panes(ws, "E5")
    set_print_setup(ws)

    # ── Annotation: helper function names ────────────────────────────────────
    ws.row_dimensions[26].height = 14
    ws.cell(row=26, column=2, value="Functions demonstrated:").font = _font(9, bold=True, color="404040")

    helpers = [
        "apply_section_header()  -- navy header rows (rows 6, 14, 20)",
        "apply_data_row()        -- rows 7-11, 15-17, 21-24 (5 style variants)",
        "apply_total_row()       -- rows 12, 18 (bold + thick top border)",
        "apply_spacer_row()      -- rows 5, 13, 19 (6pt height)",
        "apply_alternating_shading()  -- grey on even rows 7-24",
        "freeze_panes()          -- frozen at E5",
        "set_column_widths()     -- A=4, B=35, C=8, D=12",
        "set_print_setup()       -- landscape, fit to 1 page wide",
    ]
    for i, txt in enumerate(helpers):
        r = 27 + i
        ws.row_dimensions[r].height = 14
        ws.cell(row=r, column=2, value=txt).font = _font(9, color="606060")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    wb = Workbook()
    register_styles(wb)

    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    build_styles_sheet(wb)
    build_templates_sheet(wb)

    path = os.path.join(os.path.dirname(__file__), "test_formatting.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    # Verify named styles
    registered = wb.named_styles
    expected = ["input_cell", "formula_cell", "link_cell", "header_cell",
                "section_header", "total_row", "warning_cell", "assumption_cell"]
    for name in expected:
        assert name in registered, f"MISSING named style: {name}"
    print(f"Named styles registered: {len(registered)} ({', '.join(sorted(registered))})")

    # Verify Styles sheet
    ws_s = wb["Styles"]
    assert ws_s["C5"].font.color.rgb[-6:].upper() == "0000FF", "input_cell should be blue"
    assert ws_s["C6"].font.color.rgb[-6:].upper() == "000000", "formula_cell should be black"
    assert ws_s["C7"].font.color.rgb[-6:].upper() == "008000", "link_cell should be green"
    assert ws_s["C8"].font.color.rgb[-6:].upper() == "FF0000", "warning_cell should be red"
    print("Styles sheet assertions: PASS")

    # Verify Templates sheet
    ws_t = wb["Templates"]
    assert ws_t.freeze_panes == "E5", f"freeze_panes expected E5, got {ws_t.freeze_panes}"
    assert ws_t.row_dimensions[5].height == 6,  "spacer row should be 6pt"
    assert ws_t.row_dimensions[6].height == 20, "section header should be 20pt"
    print("Templates sheet assertions: PASS")

    print("ALL ASSERTIONS PASSED -- open test_formatting.xlsx for visual review")


if __name__ == "__main__":
    main()
