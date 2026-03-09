"""
excel_engine.tabs.tab_cover
============================
Cover sheet builder — project identity, metadata, and color coding legend.

Public function:
    build_cover_tab(wb, config) -> None

Layout (EXCEL_SPEC.md):
    Row  1:  Project name — 20pt bold, merged B1:H1
    Row  2:  Project address
    Row  3:  Asset type | Phase count | State
    Row  4:  (blank spacer)
    Row  5:  Developer / Sponsor name
    Row  6:  Report type (varies by user role — USER_ROLES.md)
    Row  7:  Model date (today's date, "MMMM D, YYYY")
    Row  8:  (blank spacer)
    Row  9:  "CONFIDENTIAL — FOR DISCUSSION PURPOSES ONLY"
    Row 10:  "CELL COLOR LEGEND" header
    Rows 11-15: Color coding legend (one item per row)

Styling:
    - Dark navy background RGB(31,73,125) = #1F497D, white text throughout
    - No gridlines
    - Tab color: dark navy
    - Column widths: A=4, B=35, C-H=20
    - Print: portrait, fit to 1 page
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from openpyxl.styles import Alignment

from excel_engine.formatting.styles import (
    BLUE_INPUT,
    GREEN_LINK,
    NAVY,
    RED_WARNING,
    WHITE,
    YELLOW_FILL,
    _fill,
    _font,
)

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig


# ── Role → report title mapping (USER_ROLES.md, Cover Tab Customization) ─────
_ROLE_LABELS = {
    "developer":   "Development Financial Analysis — Confidential",
    "lender":      "Construction Loan Underwriting Package",
    "mezz":        "Mezzanine Investment Analysis",
    "lp":          "Investment Summary — LP Returns",
    "underwriter": "Project Underwriting — Insurance Assessment",
}

# ── Asset type display names ──────────────────────────────────────────────────
_ASSET_LABELS = {
    "condo":     "For-Sale Condominium",
    "btr":       "Build-to-Rent / Multifamily",
    "mixed_use": "Mixed-Use",
    "townhome":  "Townhome / Low-Rise For-Sale",
}


# ── Public function ───────────────────────────────────────────────────────────

def build_cover_tab(wb, config: "ProjectConfig") -> None:
    """
    Create (or overwrite) the Cover worksheet in wb.
    Applies all styling per EXCEL_SPEC.md.
    """
    # ── Create / select worksheet ─────────────────────────────────────────────
    if "Cover" in wb.sheetnames:
        del wb["Cover"]
    ws = wb.create_sheet("Cover", 0)

    ws.sheet_properties.tabColor = NAVY
    ws.sheet_view.showGridLines  = False

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 35
    for col in ["C", "D", "E", "F", "G", "H"]:
        ws.column_dimensions[col].width = 20

    # ── Fill entire background navy (rows 1–20) ───────────────────────────────
    for r in range(1, 21):
        for c in range(1, 9):   # A–H
            ws.cell(row=r, column=c).fill = _fill(NAVY)

    # ── Internal helper ───────────────────────────────────────────────────────
    def _cell(row, col, value, size=10, bold=False, h="left"):
        """Write a navy-background white-text cell."""
        cell           = ws.cell(row=row, column=col, value=value)
        cell.font      = _font(size, bold=bold, color=WHITE)
        cell.fill      = _fill(NAVY)
        cell.alignment = Alignment(horizontal=h, vertical="center")
        return cell

    # ── Row 1: Project name ───────────────────────────────────────────────────
    ws.row_dimensions[1].height = 40
    title           = ws.cell(row=1, column=2, value=config.project_name)
    title.font      = _font(20, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B1:H1")

    # ── Row 2: Address ────────────────────────────────────────────────────────
    ws.row_dimensions[2].height = 18
    addr = f"{config.project_address},  {config.city},  {config.state}"
    _cell(2, 2, addr)
    ws.merge_cells("B2:H2")

    # ── Row 3: Asset type | Phases | State ────────────────────────────────────
    ws.row_dimensions[3].height = 18
    asset_label = _ASSET_LABELS.get(config.asset_type, config.asset_type)
    num_phases  = len(config.phases)
    phase_label = f"{num_phases} Phase{'s' if num_phases != 1 else ''}"
    meta_line   = f"{asset_label}  |  {phase_label}  |  {config.state}"
    _cell(3, 2, meta_line)
    ws.merge_cells("B3:H3")

    # ── Row 4: spacer ─────────────────────────────────────────────────────────
    ws.row_dimensions[4].height = 8

    # ── Row 5: Developer / Sponsor ────────────────────────────────────────────
    ws.row_dimensions[5].height = 16
    _cell(5, 2, "Developer / Sponsor", size=9)
    # No developer_name field yet — use project_name as placeholder per Step 4.2
    _cell(5, 3, config.project_name, size=10, bold=True)
    ws.merge_cells("C5:H5")

    # ── Row 6: Report type ────────────────────────────────────────────────────
    ws.row_dimensions[6].height = 16
    report_label = _ROLE_LABELS.get(config.user_role, "Financial Model")
    _cell(6, 2, "Report Type", size=9)
    _cell(6, 3, report_label, size=10, bold=True)
    ws.merge_cells("C6:H6")

    # ── Row 7: Model date ─────────────────────────────────────────────────────
    ws.row_dimensions[7].height = 16
    _cell(7, 2, "Model Date", size=9)
    date_cell               = ws.cell(row=7, column=3, value=date.today())
    date_cell.font          = _font(10, bold=True, color=WHITE)
    date_cell.fill          = _fill(NAVY)
    date_cell.number_format = "MMMM D, YYYY"
    date_cell.alignment     = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("C7:H7")

    # ── Row 8: spacer ─────────────────────────────────────────────────────────
    ws.row_dimensions[8].height = 12

    # ── Row 9: Confidentiality notice ─────────────────────────────────────────
    ws.row_dimensions[9].height = 20
    conf           = ws.cell(row=9, column=2,
                              value="CONFIDENTIAL \u2014 FOR DISCUSSION PURPOSES ONLY")
    conf.font      = _font(10, bold=True, color="FFDD44")   # gold accent
    conf.fill      = _fill(NAVY)
    conf.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B9:H9")

    # ── Row 10: Color legend header ───────────────────────────────────────────
    ws.row_dimensions[10].height = 18
    legend_hdr           = ws.cell(row=10, column=2, value="CELL COLOR LEGEND")
    legend_hdr.font      = _font(11, bold=True, color=WHITE)
    legend_hdr.fill      = _fill(NAVY)
    legend_hdr.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B10:H10")

    # ── Rows 11–15: Legend items ──────────────────────────────────────────────
    legend_items = [
        # (row, font_color, fill_color, description)
        (11, BLUE_INPUT,  None,        "Blue text \u2014 hardcoded user input (change freely)"),
        (12, "000000",    None,        "Black text \u2014 formula / calculated value (do not edit)"),
        (13, GREEN_LINK,  None,        "Green text \u2014 cross-sheet formula link (do not edit)"),
        (14, RED_WARNING, None,        "Red bold text \u2014 warning or error requiring attention"),
        (15, BLUE_INPUT,  YELLOW_FILL, "Yellow fill \u2014 key assumption requiring review"),
    ]

    for r, font_color, fill_color, desc in legend_items:
        ws.row_dimensions[r].height = 18

        # Sample cell (col B) — shows the actual style
        sample           = ws.cell(row=r, column=2, value="Sample")
        sample.font      = _font(10, bold=(font_color == RED_WARNING), color=font_color)
        sample.fill      = _fill(fill_color) if fill_color else _fill(NAVY)
        sample.alignment = Alignment(horizontal="center", vertical="center")

        # Description (cols C–H)
        desc_cell            = ws.cell(row=r, column=3, value=desc)
        desc_cell.font       = _font(10, color=WHITE)
        desc_cell.fill       = _fill(NAVY)
        desc_cell.alignment  = Alignment(horizontal="left", vertical="center")
        ws.merge_cells(f"C{r}:H{r}")

    # ── Rows 16–20: bottom padding ────────────────────────────────────────────
    for r in range(16, 21):
        ws.row_dimensions[r].height = 15

    # ── Print setup: portrait, fit to 1 page ─────────────────────────────────
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 1


# ── Self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..")))

    from openpyxl import Workbook

    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles

    config = ProjectConfig()
    wb     = Workbook()
    register_styles(wb)

    build_cover_tab(wb, config)

    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_cover.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws = wb["Cover"]
    # Assertions
    assert ws["B1"].value == config.project_name,           "Row 1: project name"
    assert config.city in ws["B2"].value,                   "Row 2: city in address"
    assert config.state in ws["B3"].value,                  "Row 3: state in meta line"
    assert ws["C5"].value == config.project_name,           "Row 5: developer = project name"
    assert "Development Financial Analysis" in ws["C6"].value, "Row 6: developer role label"
    assert "\u2014" in ws["B9"].value,                      "Row 9: em dash in confidential"
    assert ws["B10"].value == "CELL COLOR LEGEND",          "Row 10: legend header"
    assert ws["B11"].value == "Sample",                     "Row 11: first legend item"
    assert ws["B1"].font.size == 20,                        "Row 1: 20pt font"
    assert ws.sheet_view.showGridLines is False,            "No gridlines"
    assert ws.sheet_properties.tabColor.value.upper()[-6:] == NAVY.upper(), "Tab color navy"

    print(f"  B1  (project name): {ws['B1'].value}")
    print(f"  B2  (address):      {ws['B2'].value}")
    print(f"  B3  (meta):         {ws['B3'].value}")
    print(f"  C5  (developer):    {ws['C5'].value}")
    print(f"  C6  (report type):  {ws['C6'].value}")
    print(f"  B9  (confidential): {ws['B9'].value}")
    print(f"  B10 (legend hdr):   {ws['B10'].value}")
    print("  ALL ASSERTIONS PASSED")
