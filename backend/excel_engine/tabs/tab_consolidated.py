"""
excel_engine.tabs.tab_consolidated
=====================================
Consolidated cash flow tab — sums all active phases into a single timeline.

Public function:
    build_consolidated_tab(wb, config, all_phase_data, total_months) -> None

    all_phase_data: list[dict], one per active phase:
        [{"phase_num": 1}, {"phase_num": 2}, ...]
        Phase worksheets must already exist in wb before calling this function.

Strategy
--------
Rather than duplicating the Phase tab row-numbering logic, this module SCANS
the already-built Phase 1 worksheet to discover row positions and structure,
then builds Consolidated rows in the same order by writing cross-sheet formulas.

For each row in Phase 1 (rows 8+):
  - Section header (navy fill) → replicated as same section header
  - Spacer (height ≤ 6)        → replicated as spacer
  - Data row                   → cross-sheet formula per month:
      units/$ rows  : =SUM('Phase 1'!Ext, 'Phase 2'!Ext, ...)  [additive]
      flag rows     : =MAX('Phase 1'!Ext, 'Phase 2'!Ext, ...)  [OR logic]
      % rows        : ='Phase 1'!Ext                            [link only, non-additive]
      area metrics  : =SUM('Phase 1'!D{r}, ...)                 [col D only]

Additional section at the bottom (not in Phase tab):
  CONSOLIDATED RETURNS
    - Dates row (actual date values, hidden — needed for XIRR)
    - Consolidated Unlevered IRR   =XIRR(ufcf_row, dates_row)
    - Consolidated Levered IRR     =XIRR(lfcf_row, dates_row)
    - Equity Multiple              =SUMIF(lfcf>0) / ABS(SUMIF(lfcf<0))
    - Net Profit Margin            =(Gross Rev - Total Costs) / Gross Rev

Tab color: dark green ("375623")
Freeze: E8  (same as Phase tab)

Test: With a single-phase config, every monthly cell in Consolidated must
equal the corresponding cell in Phase 1 (single-phase identity check).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

from excel_engine.formatting.styles import (
    BLACK,
    CURRENCY_MILLIONS,
    CURRENCY_THOUSANDS,
    GREEN_LINK,
    INTEGER_FORMAT,
    IRR_FORMAT,
    MULTIPLE_FORMAT,
    NAVY,
    PERCENTAGE,
    SF_FORMAT,
    _font,
    _thick_top_border,
    style_column_header,
    style_link,
    style_section_header,
    style_total,
)
from excel_engine.formatting.templates import (
    apply_alternating_shading,
    apply_section_header,
    freeze_panes,
    set_print_setup,
    write_month_headers,
)
from excel_engine.utils.date_utils import add_months

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig


# ── Public builder ─────────────────────────────────────────────────────────────

def build_consolidated_tab(
    wb,
    config: "ProjectConfig",
    all_phase_data: list[dict],
    total_months: int,
    display_units: str = "thousands",
) -> None:
    """
    Build (or replace) the Consolidated worksheet in wb.

    Parameters
    ----------
    wb              : openpyxl Workbook — Phase worksheets must already exist
    config          : ProjectConfig — provides model_start_date
    all_phase_data  : list[dict]  — e.g. [{"phase_num": 1}, {"phase_num": 2}]
    total_months    : int
    display_units   : "thousands" or "millions"
    """
    model_start_date = config.model_start_date
    phase_names = [f"Phase {pd['phase_num']}" for pd in all_phase_data]
    n_phases    = len(phase_names)

    # All referenced Phase worksheets must already be in the workbook
    for pn in phase_names:
        if pn not in wb.sheetnames:
            raise ValueError(f"Worksheet '{pn}' not found in workbook. Build Phase tabs first.")

    # ── Create worksheet ──────────────────────────────────────────────────────
    if "Consolidated" in wb.sheetnames:
        del wb["Consolidated"]
    ws = wb.create_sheet("Consolidated")
    ws.sheet_properties.tabColor = "375623"   # dark green — EXCEL_SPEC.md
    ws.sheet_view.showGridLines   = False

    # ── Column constants (same as Phase tab) ──────────────────────────────────
    FC     = 5                           # first monthly data column (E)
    LC     = FC + total_months - 1
    LC_LTR = get_column_letter(LC)

    CURR_FMT  = CURRENCY_THOUSANDS if display_units == "thousands" else CURRENCY_MILLIONS
    scale_lbl = "$000s"            if display_units == "thousands" else "$MM"

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 35
    ws.column_dimensions["C"].width = 10
    ws.column_dimensions["D"].width = 14
    for t in range(total_months):
        ws.column_dimensions[get_column_letter(FC + t)].width = 10

    # ── Reference Phase 1 worksheet for structure ─────────────────────────────
    p1_ws      = wb[phase_names[0]]
    p1_max_row = p1_ws.max_row

    NAVY_RGB = "1F497D"

    def _is_section_header(row: int) -> bool:
        """True if row is a navy section header (detected via col A fill)."""
        cell = p1_ws.cell(row=row, column=1)
        fill = cell.fill
        return (
            fill.patternType == "solid"
            and fill.fgColor.rgb[-6:].upper() == NAVY_RGB.upper()
        )

    def _is_spacer(row: int) -> bool:
        """True if row height ≤ 6 and col B label is blank."""
        h = p1_ws.row_dimensions[row].height
        return (h is not None and h <= 6 and not p1_ws.cell(row=row, column=2).value)

    def _xref_formula(row: int, col_ltr: str, units_hint, b_label) -> str:
        """
        Return the appropriate cross-sheet formula for this row/column combination.

        - flag rows  → MAX() across all phases
        - % rows     → link Phase 1 only  (percentages aren't additive)
        - price rows → link Phase 1 only
        - all others → SUM across all phases (or single-phase link)
        """
        label = str(b_label or "")
        is_flag  = (units_hint == "flag")
        is_pct   = (units_hint == "%")
        is_price = "Price / Unit" in label

        if is_flag:
            if n_phases == 1:
                return f"='{phase_names[0]}'!{col_ltr}{row}"
            refs = ",".join(f"'{pn}'!{col_ltr}{row}" for pn in phase_names)
            return f"=MAX({refs})"

        if is_pct or is_price:
            # Non-additive: link to Phase 1 only
            return f"='{phase_names[0]}'!{col_ltr}{row}"

        # Additive rows: SUM (or simple link for single phase)
        if n_phases == 1:
            return f"='{phase_names[0]}'!{col_ltr}{row}"
        return "=" + "+".join(f"'{pn}'!{col_ltr}{row}" for pn in phase_names)

    def _consol_style(cell, fmt=None, bold=False, thick_top=False):
        """Apply green link style (with optional bold + thick top border)."""
        cell.font      = Font(name="Calibri", size=10, bold=bold, color=GREEN_LINK)
        cell.alignment = Alignment(horizontal="left", vertical="center")
        if fmt and fmt != "General":
            cell.number_format = fmt
        if thick_top:
            cell.border = _thick_top_border()

    # ─────────────────────────────────────────────────────────────────────────
    # HEADER BLOCK — Rows 1–7 (identical structure to Phase tab)
    # ─────────────────────────────────────────────────────────────────────────
    title = ws.cell(row=1, column=2,
                    value="Consolidated \u2014 All Phases Monthly Cash Flow")
    title.font      = Font(name="Calibri", size=14, bold=True, color=BLACK)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B1:D1")
    ws.row_dimensions[1].height = 28

    ws.row_dimensions[2].height = 6

    note = ws.cell(row=3, column=2,
                   value=f"$ in {display_units} unless noted | All Phases Combined")
    note.font = _font(9, color="808080")
    ws.row_dimensions[3].height = 14

    ws.row_dimensions[4].height = 6

    for cn, lbl in [(2, "DESCRIPTION"), (3, "UNITS"), (4, "TOTAL")]:
        style_column_header(ws.cell(row=5, column=cn, value=lbl))
    write_month_headers(ws, 5, model_start_date, total_months, start_col=FC)
    ws.row_dimensions[5].height = 20

    ws.row_dimensions[6].height = 6
    ws.row_dimensions[7].height = 6

    freeze_panes(ws, "E8")

    # ─────────────────────────────────────────────────────────────────────────
    # SCAN AND MIRROR Phase 1 rows 8 → max_row
    # ─────────────────────────────────────────────────────────────────────────
    row_labels: dict[str, int] = {}   # label string → row number

    for r in range(8, p1_max_row + 1):
        p1_height = p1_ws.row_dimensions[r].height or 15

        # ── Case 1: Section header ────────────────────────────────────────────
        if _is_section_header(r):
            hdr_text = p1_ws.cell(row=r, column=1).value or ""
            n_cols   = LC - 1 + 1     # span A through last data col
            apply_section_header(ws, r, hdr_text, n_cols, start_col="A")
            ws.row_dimensions[r].height = 20
            continue

        # ── Case 2: Spacer ────────────────────────────────────────────────────
        if _is_spacer(r):
            ws.row_dimensions[r].height = 6
            continue

        # ── Case 3: Data row ──────────────────────────────────────────────────
        b_cell  = p1_ws.cell(row=r, column=2)
        c_cell  = p1_ws.cell(row=r, column=3)
        b_label = b_cell.value
        c_hint  = c_cell.value    # units string, e.g. "$000s", "SF", "flag", "%"

        ws.row_dimensions[r].height = p1_height

        if b_label:
            lc = ws.cell(row=r, column=2, value=b_label)
            lc.font      = _font(10)
            lc.alignment = Alignment(horizontal="left", vertical="center")
            row_labels[str(b_label)] = r

        if c_hint:
            uc = ws.cell(row=r, column=3, value=c_hint)
            uc.font = _font(9, color="808080")

        # Determine bold flag from Phase 1 (total rows are bold)
        p1_sample = None
        for t in range(total_months):
            v = p1_ws.cell(row=r, column=FC + t).value
            if v is not None:
                p1_sample = p1_ws.cell(row=r, column=FC + t)
                break

        is_bold    = bool(p1_sample and p1_sample.font and p1_sample.font.bold)
        thick_top  = is_bold  # total rows have bold font + thick border in Phase tab
        sample_fmt = (p1_sample.number_format if p1_sample else None) or CURR_FMT
        if sample_fmt == "General":
            sample_fmt = CURR_FMT

        # ── Write monthly cross-sheet formulas ────────────────────────────────
        for t in range(total_months):
            p1_cell = p1_ws.cell(row=r, column=FC + t)
            if p1_cell.value is None:
                # Only write formula where Phase 1 has data (or it's a formula cell)
                # For multi-phase, both phases would need checking — V1: use Phase 1 as guide
                continue

            col_ltr = get_column_letter(FC + t)
            formula = _xref_formula(r, col_ltr, c_hint, b_label)

            p1_fmt  = p1_cell.number_format
            if not p1_fmt or p1_fmt == "General":
                p1_fmt = sample_fmt

            cell = ws.cell(row=r, column=FC + t, value=formula)
            _consol_style(cell, fmt=p1_fmt, bold=is_bold, thick_top=False)
            # thick top border only on label col (B) for visual clarity; monthly cols stay clean

        # ── Col D formula ─────────────────────────────────────────────────────
        d_cell  = p1_ws.cell(row=r, column=4)
        d_val   = d_cell.value
        d_fmt   = (d_cell.number_format or sample_fmt)
        if d_fmt == "General":
            d_fmt = sample_fmt

        if d_val is None:
            pass  # no col D in Phase 1 → no col D in Consolidated

        elif isinstance(d_val, str) and d_val.startswith("=SUM"):
            # Phase 1 uses =SUM(EXX:LCXX) → Consolidated uses same pattern
            d_formula = f"=SUM(E{r}:{LC_LTR}{r})"
            dc = ws.cell(row=r, column=4, value=d_formula)
            _consol_style(dc, fmt=d_fmt, bold=is_bold, thick_top=thick_top)

        elif isinstance(d_val, (int, float)):
            # Static scalar (area metrics, flags): SUM across Phase D cols
            if c_hint == "flag":
                # MAX for flags
                if n_phases == 1:
                    d_formula = f"='{phase_names[0]}'!D{r}"
                else:
                    refs = ",".join(f"'{pn}'!D{r}" for pn in phase_names)
                    d_formula = f"=MAX({refs})"
            elif c_hint == "%":
                d_formula = f"='{phase_names[0]}'!D{r}"
            else:
                if n_phases == 1:
                    d_formula = f"='{phase_names[0]}'!D{r}"
                else:
                    d_formula = "=" + "+".join(f"'{pn}'!D{r}" for pn in phase_names)
            dc = ws.cell(row=r, column=4, value=d_formula)
            _consol_style(dc, fmt=d_fmt, bold=is_bold, thick_top=thick_top)

        elif isinstance(d_val, str) and d_val.startswith("="):
            # Phase 1 has a non-SUM formula in col D (e.g. peak balance, max LTC)
            # Link to Phase 1 for now
            dc = ws.cell(row=r, column=4, value=f"='{phase_names[0]}'!D{r}")
            _consol_style(dc, fmt=d_fmt)

        # Bold label cell for total rows
        if is_bold:
            lc = ws.cell(row=r, column=2)
            lc.font   = Font(name="Calibri", size=10, bold=True, color=BLACK)
            lc.border = _thick_top_border()

    # ─────────────────────────────────────────────────────────────────────────
    # CONSOLIDATED RETURNS — rows after the Phase mirror block
    # ─────────────────────────────────────────────────────────────────────────
    r = p1_max_row + 1
    ws.row_dimensions[r].height = 12   # spacer before returns section
    r += 1

    # Section header
    n_cols = LC - 1 + 1
    apply_section_header(ws, r, "CONSOLIDATED RETURNS", n_cols, start_col="A")
    ws.row_dimensions[r].height = 20
    r += 1

    # Locate UFCF and LFCF rows (established during Phase mirror scan)
    r_ufcf_row = row_labels.get("Unlevered Free Cash Flow")
    r_lfcf_row = row_labels.get("= Levered Free Cash Flow")
    r_gross_rv  = row_labels.get("Total Gross Revenue")
    r_tot_costs = row_labels.get("Total Costs")

    # Dates row — actual date values for XIRR (hidden-style, grey small text)
    r_dates = r
    dates_lbl = ws.cell(row=r, column=2, value="[Dates — XIRR helper]")
    dates_lbl.font = _font(8, color="C0C0C0")
    ws.row_dimensions[r].height = 12
    for t in range(total_months):
        dt   = add_months(model_start_date, t)
        cell = ws.cell(row=r, column=FC + t, value=dt)
        cell.number_format = "MM/DD/YYYY"
        cell.font          = _font(8, color="C0C0C0")
    r += 1

    # ── Unlevered IRR ──────────────────────────────────────────────────────────
    r_ul_irr = r
    _lbl_row(ws, r, "Consolidated Unlevered IRR", bold=True)
    ws.row_dimensions[r].height = 18
    if r_ufcf_row:
        formula = (f"=IFERROR(XIRR(E{r_ufcf_row}:{LC_LTR}{r_ufcf_row},"
                   f"E{r_dates}:{LC_LTR}{r_dates},0.15),0)")
        dc = ws.cell(row=r, column=4, value=formula)
        _consol_style(dc, fmt=IRR_FORMAT, bold=True)
    r += 1

    # ── Levered IRR ────────────────────────────────────────────────────────────
    r_lv_irr = r
    _lbl_row(ws, r, "Consolidated Levered IRR", bold=True)
    ws.row_dimensions[r].height = 18
    if r_lfcf_row:
        formula = (f"=IFERROR(XIRR(E{r_lfcf_row}:{LC_LTR}{r_lfcf_row},"
                   f"E{r_dates}:{LC_LTR}{r_dates},0.15),0)")
        dc = ws.cell(row=r, column=4, value=formula)
        _consol_style(dc, fmt=IRR_FORMAT, bold=True)
    r += 1

    # ── Equity Multiple ────────────────────────────────────────────────────────
    r_em = r
    _lbl_row(ws, r, "Equity Multiple", bold=True)
    ws.row_dimensions[r].height = 18
    if r_lfcf_row:
        formula = (f"=IFERROR("
                   f"SUMIF(E{r_lfcf_row}:{LC_LTR}{r_lfcf_row},\">0\")"
                   f"/ABS(SUMIF(E{r_lfcf_row}:{LC_LTR}{r_lfcf_row},\"<0\")),0)")
        dc = ws.cell(row=r, column=4, value=formula)
        _consol_style(dc, fmt=MULTIPLE_FORMAT, bold=True)
    r += 1

    # ── Net Profit Margin ──────────────────────────────────────────────────────
    r_margin = r
    _lbl_row(ws, r, "Net Profit Margin", bold=True)
    ws.row_dimensions[r].height = 18
    if r_gross_rv and r_tot_costs:
        formula = (f"=IFERROR("
                   f"(SUM(E{r_gross_rv}:{LC_LTR}{r_gross_rv})"
                   f"-SUM(E{r_tot_costs}:{LC_LTR}{r_tot_costs}))"
                   f"/SUM(E{r_gross_rv}:{LC_LTR}{r_gross_rv}),0)")
        dc = ws.cell(row=r, column=4, value=formula)
        _consol_style(dc, fmt=PERCENTAGE, bold=True)
    r += 1

    # ── Net Profit ($) ──────────────────────────────────────────────────────────
    r_net_profit = r
    _lbl_row(ws, r, "Net Profit (Total)", bold=True)
    ws.row_dimensions[r].height = 18
    if r_gross_rv and r_tot_costs:
        formula = (f"=SUM(E{r_gross_rv}:{LC_LTR}{r_gross_rv})"
                   f"-SUM(E{r_tot_costs}:{LC_LTR}{r_tot_costs})")
        dc = ws.cell(row=r, column=4, value=formula)
        _consol_style(dc, fmt=CURR_FMT, bold=True, thick_top=True)
    r += 1

    # ── Print + shading ────────────────────────────────────────────────────────
    apply_alternating_shading(ws, 8, r - 1, "A", LC_LTR)
    set_print_setup(ws)


# ── Module-level helper (not exported) ────────────────────────────────────────

def _lbl_row(ws, row: int, text: str, bold: bool = False) -> None:
    """Write a plain label in col B of ws."""
    cell = ws.cell(row=row, column=2, value=text)
    cell.font      = Font(name="Calibri", size=10, bold=bold, color=BLACK)
    cell.alignment = Alignment(horizontal="left", vertical="center")


# ── Self-test ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..")))

    from openpyxl import Workbook

    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.tabs.tab_config import build_config_tab
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_phase import build_phase_tab
    from excel_engine.utils.date_utils import total_model_months

    config   = ProjectConfig()
    n_months = total_model_months(config)
    phase    = config.phases[0]

    l0 = calculate_layer0(phase, config.model_start_date, n_months)
    l2 = calculate_layer2(l0, phase, config.model_start_date, n_months)
    l3 = calculate_layer3(l2["levered_free_cash_flow"], phase,
                          config.model_start_date, n_months)

    wb = Workbook()
    register_styles(wb)
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    build_cover_tab(wb, config)
    build_config_tab(wb, config)
    build_phase_tab(wb, phase, l0, l2, l3,
                    config.model_start_date, n_months, phase_num=1)

    # Build Consolidated (Phase 1 must exist already)
    build_consolidated_tab(wb, config, [{"phase_num": 1}], n_months)

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_consolidated.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    p1_ws   = wb["Phase 1"]
    cons_ws = wb["Consolidated"]

    # ── Structural assertions ─────────────────────────────────────────────────
    assert cons_ws.freeze_panes == "E8",          "Freeze E8"
    assert cons_ws.sheet_view.showGridLines is False, "No gridlines"
    expected_color = "375623"
    actual_color   = cons_ws.sheet_properties.tabColor.value[-6:].upper()
    assert actual_color == expected_color.upper(), \
        f"Tab color green: expected {expected_color}, got {actual_color}"
    assert cons_ws["A8"].value == p1_ws["A8"].value, "Section header mirrors Phase 1"

    # ── Single-phase identity: Consolidated cell == Phase 1 cell (for non-blank) ──
    mismatches = []
    FC = 5
    for r in range(8, p1_ws.max_row + 1):
        for t in range(n_months):
            col_idx = FC + t
            p1_val  = p1_ws.cell(row=r, column=col_idx).value
            co_val  = cons_ws.cell(row=r, column=col_idx).value
            if p1_val is None and co_val is None:
                continue
            if p1_val is not None and co_val is None:
                continue   # Consolidated skips None cells from Phase 1 — OK
            if co_val is not None:
                # Consolidated cell should be a formula referencing Phase 1
                assert str(co_val).startswith("="), \
                    f"Row {r} col {col_idx}: expected formula, got {co_val!r}"
                assert "Phase 1" in str(co_val), \
                    f"Row {r} col {col_idx}: formula missing 'Phase 1': {co_val!r}"

    # ── Returns section must exist ────────────────────────────────────────────
    found_labels = set()
    for row in cons_ws.iter_rows(min_col=2, max_col=2):
        for cell in row:
            if cell.value:
                found_labels.add(str(cell.value))

    for expected in ["Consolidated Unlevered IRR", "Consolidated Levered IRR",
                     "Equity Multiple", "Net Profit Margin"]:
        assert expected in found_labels, f"Missing label: {expected}"

    # ── XIRR formula references the dates row ─────────────────────────────────
    for row in cons_ws.iter_rows(min_col=2, max_col=2):
        for cell in row:
            if cell.value == "Consolidated Unlevered IRR":
                d = cons_ws.cell(row=cell.row, column=4).value
                assert "XIRR" in str(d), f"IRR cell missing XIRR: {d}"
                break

    print("\n  ALL ASSERTIONS PASSED")
    print(f"  Sheets: {wb.sheetnames}")
    print(f"  Consolidated rows: {cons_ws.max_row}")
    print(f"  Phase 1 rows: {p1_ws.max_row}")
    print(f"  Row labels found: {len(found_labels)}")
