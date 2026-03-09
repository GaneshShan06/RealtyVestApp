"""
excel_engine.tabs.tab_sensitivity
====================================
Sensitivity analysis tab — 5×5 grid showing how an output metric changes
across two user-selected model variables.

Public functions:
    compute_sensitivity_grid(config) -> dict
        Run the model 25 times and return grid data (base_results).

    build_sensitivity_tab(wb, config, base_results) -> None
        Write the Sensitivity worksheet using pre-computed grid.

base_results dict:
    "grid"       : list[list[float]]  5 rows (outer=y) × 5 cols (inner=x)
    "base_x_idx" : int               index of base case in x_range (default 2)
    "base_y_idx" : int               index of base case in y_range (default 2)

Excel layout (per EXCEL_SPEC.md):
    Rows 1-3   : Navy title block (title + project name)
    Row  4     : spacer
    Rows 5-7   : Label rows (X-axis variable, Y-axis variable, Output Metric)
    Row  8     : Base-case summary row
    Row  9     : spacer
    Row 10     : Column header row  — top-left = metric label, cols C-G = x-values
    Rows 11-15 : 5 data rows        — col B = y-values, cols C-G = grid cells
    Row  16    : spacer
    Row  17    : Legend row

Coloring strategy (both mechanisms active):
    1. Python-computed PatternFill on each cell (visible in all readers/exports)
       Top 20%  → green (#C6EFCE)
       Middle   → yellow (#FFEB9C)
       Bottom 20% → red (#FFC7CE)
    2. Excel ColorScaleRule conditional formatting on the grid range
       (overrides static fills in Excel; provides smooth continuous gradient)
    Base case cell gets medium border regardless of color tier.

Tab color: orange (#E26B0A, per EXCEL_SPEC.md Sensitivity/Stress)
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING

from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from excel_engine.formatting.styles import (
    NAVY,
    WHITE,
    _fill,
    _font,
    style_formula,
    style_input,
)
from excel_engine.formatting.templates import apply_spacer_row

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig

# ── Constants ─────────────────────────────────────────────────────────────────
_TAB_COLOR   = "E26B0A"   # orange
_N_X         = 5
_N_Y         = 5
_DATA_ROW_HT = 20

# Static fill colors (traffic-light, muted Excel palette)
_FILL_GREEN  = PatternFill("solid", fgColor="C6EFCE")
_FILL_YELLOW = PatternFill("solid", fgColor="FFEB9C")
_FILL_RED    = PatternFill("solid", fgColor="FFC7CE")
_FILL_NONE   = PatternFill("none")

# Excel ColorScale colors (used for the CF rule — same palette)
_CF_LOW_COLOR  = "FFC7CE"   # red    (lowest value)
_CF_MID_COLOR  = "FFEB9C"   # yellow (50th percentile)
_CF_HIGH_COLOR = "C6EFCE"   # green  (highest value)

# Column indices
_COL_A  = 1   # row flag
_COL_B  = 2   # y-variable axis (left axis labels)
_COL_C  = 3   # x_val_0
_COL_D  = 4   # x_val_1
_COL_E  = 5   # x_val_2  (base case column, default)
_COL_F  = 6   # x_val_3
_COL_G  = 7   # x_val_4
_GRID_COLS = [_COL_C, _COL_D, _COL_E, _COL_F, _COL_G]   # x-col indices, 0..4

# Variable display labels
_VARIABLE_LABELS: dict[str, str] = {
    "price_per_sf":              "Price Per SF ($/SF)",
    "construction_cost_per_sf":  "Hard Cost Per SF ($/SF)",
    "land_cost":                 "Land Cost ($)",
    "construction_duration_mo":  "Construction Duration (months)",
    "ltc_pct":                   "Loan-to-Cost Ratio (%)",
    "interest_rate":             "Construction Loan Rate (%)",
    "presale_pct_required":      "Pre-Sale Required (%)",
    "soft_cost_pct":             "Soft Cost (% of Hard Cost)",
}

_METRIC_LABELS: dict[str, str] = {
    "levered_irr":        "Levered IRR",
    "unlevered_irr":      "Unlevered IRR",
    "lp_equity_multiple": "LP Equity Multiple",
    "net_profit":         "Net Profit ($)",
    "profit_margin":      "Profit Margin (%)",
}

# Variables stored as rates (0.08 = 8%) — display with %
_PCT_VARIABLES = {"ltc_pct", "interest_rate", "presale_pct_required", "soft_cost_pct"}

# Direction: True if higher value = better outcome (green)
# All current metrics are "higher is better" (IRR, EM, profit)
_HIGHER_IS_BETTER: dict[str, bool] = {
    "levered_irr":        True,
    "unlevered_irr":      True,
    "lp_equity_multiple": True,
    "net_profit":         True,
    "profit_margin":      True,
}


# ── Formatting helpers ────────────────────────────────────────────────────────

def _fmt_var_val(variable: str, value: float) -> str:
    """Format a variable value for display as a column/row header."""
    if variable in _PCT_VARIABLES:
        return f"{value:.1%}"
    if variable == "construction_duration_mo":
        return f"{int(value)} mo"
    if variable == "land_cost":
        return f"${value / 1_000_000:.1f}M"
    return f"${value:,.0f}"


def _fmt_metric_val(metric: str, value: float) -> str:
    """Format a grid value for display in terminal output."""
    if metric in ("levered_irr", "unlevered_irr", "profit_margin"):
        return f"{value:.1%}"
    if metric == "lp_equity_multiple":
        return f"{value:.2f}x"
    return f"${value:,.0f}"


def _metric_number_format(metric: str) -> str:
    """Return openpyxl number_format string for the grid cells."""
    if metric in ("levered_irr", "unlevered_irr", "profit_margin"):
        return "0.0%"
    if metric == "lp_equity_multiple":
        return '0.00"x"'
    return '$#,##0;($#,##0);"-"'


def _tier_fill(val: float, top_threshold: float, bottom_threshold: float,
               higher_is_better: bool) -> PatternFill:
    """Return static PatternFill based on value rank."""
    if higher_is_better:
        if val >= top_threshold:
            return _FILL_GREEN
        if val <= bottom_threshold:
            return _FILL_RED
        return _FILL_YELLOW
    else:   # lower is better (cost metrics, etc.)
        if val <= bottom_threshold:
            return _FILL_GREEN
        if val >= top_threshold:
            return _FILL_RED
        return _FILL_YELLOW


# ── Grid computation ──────────────────────────────────────────────────────────

def compute_sensitivity_grid(config: "ProjectConfig") -> dict:
    """
    Run the model 25 times (5×5 grid) and return base_results.

    Each (x_val, y_val) combination modifies the config, re-runs layers 0-4,
    and extracts the output metric specified in config.sensitivity.output_metric.

    Returns
    -------
    dict with keys:
        "grid"       : list[list[float]]  outer=y rows, inner=x cols
        "base_x_idx" : int  center index in x_range (default 2)
        "base_y_idx" : int  center index in y_range (default 2)
    """
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.utils.date_utils import total_model_months
    from excel_engine.utils.irr import calculate_irr
    from api.schemas.project import ProjectConfig as _PC

    sc = config.sensitivity

    def _apply_var(d: dict, variable: str, value: float) -> None:
        """Mutate config dict in-place to set the sensitivity variable."""
        for phase in d["phases"]:
            costs  = phase["costs"]
            timing = phase["timing"]
            cl     = phase["financing"]["construction_loan"]

            if variable == "price_per_sf":
                for um in phase["unit_mix"]:
                    um["base_price_per_sf"] = value
            elif variable == "construction_cost_per_sf":
                costs["hard_cost_per_sf"] = value
            elif variable == "land_cost":
                costs["land_cost"] = value
            elif variable == "construction_duration_mo":
                timing["construction_duration_mo"] = int(round(value))
            elif variable == "ltc_pct":
                cl["ltc"] = value
            elif variable == "interest_rate":
                cl["rate"] = value
            elif variable == "presale_pct_required":
                timing["presale_pct_required"] = value
            elif variable == "soft_cost_pct":
                costs["soft_cost_pct"] = value

    def _extract_metric(l0m, l2m, l4m) -> float:
        metric = sc.output_metric
        if metric == "levered_irr":
            return calculate_irr(l2m["levered_free_cash_flow"]) or 0.0
        if metric == "unlevered_irr":
            return calculate_irr(l0m["ufcf"]) or 0.0
        if metric == "lp_equity_multiple":
            return l4m["lp_em"] or 0.0
        if metric == "net_profit":
            return l0m["net_profit"]
        if metric == "profit_margin":
            gr = l0m["total_gross_revenue"]
            return l0m["net_profit"] / gr if gr else 0.0
        return 0.0

    base_dict = config.model_dump()
    grid: list[list[float]] = []

    for y_val in sc.y_range:
        row_vals: list[float] = []
        for x_val in sc.x_range:
            d = copy.deepcopy(base_dict)
            _apply_var(d, sc.x_variable, x_val)
            _apply_var(d, sc.y_variable, y_val)
            try:
                cfg_mod = _PC.model_validate(d)
                n_mod   = total_model_months(cfg_mod)
                wf_mod  = cfg_mod.waterfall
                l0m = calculate_layer0(cfg_mod.phases[0], cfg_mod.model_start_date, n_mod)
                l2m = calculate_layer2(l0m, cfg_mod.phases[0], cfg_mod.model_start_date, n_mod)
                l3m = calculate_layer3(
                    l2m["levered_free_cash_flow"], cfg_mod.phases[0],
                    cfg_mod.model_start_date, n_mod,
                )
                l4m = calculate_layer4(l3m["common_lfcf"], wf_mod,
                                       wf_mod.lp_equity_pct, wf_mod.gp_equity_pct)
                val = _extract_metric(l0m, l2m, l4m)
            except Exception:
                val = 0.0
            row_vals.append(val)
        grid.append(row_vals)

    return {
        "grid":       grid,
        "base_x_idx": 2,   # center of 5-value range
        "base_y_idx": 2,
    }


# ── Tab builder ───────────────────────────────────────────────────────────────

def build_sensitivity_tab(
    wb,
    config: "ProjectConfig",
    base_results: dict,
) -> None:
    """
    Write the Sensitivity worksheet using pre-computed base_results.

    Parameters
    ----------
    wb           : openpyxl Workbook
    config       : ProjectConfig
    base_results : dict from compute_sensitivity_grid()
                   Keys: "grid", "base_x_idx", "base_y_idx"
    """
    # ── Create worksheet ──────────────────────────────────────────────────────
    if "Sensitivity" in wb.sheetnames:
        del wb["Sensitivity"]
    ws = wb.create_sheet("Sensitivity")

    ws.sheet_properties.tabColor = _TAB_COLOR
    ws.sheet_view.showGridLines  = False

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 28    # y-axis labels
    for col_idx in _GRID_COLS:
        ws.column_dimensions[get_column_letter(col_idx)].width = 15

    # ── Print setup ───────────────────────────────────────────────────────────
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0

    # ── Unpack inputs ─────────────────────────────────────────────────────────
    sc           = config.sensitivity
    grid         = base_results["grid"]
    base_x_idx   = base_results.get("base_x_idx", 2)
    base_y_idx   = base_results.get("base_y_idx", 2)
    metric       = sc.output_metric
    x_lbl        = _VARIABLE_LABELS.get(sc.x_variable,  sc.x_variable)
    y_lbl        = _VARIABLE_LABELS.get(sc.y_variable,  sc.y_variable)
    m_lbl        = _METRIC_LABELS.get(metric, metric)
    num_fmt      = _metric_number_format(metric)
    higher_good  = _HIGHER_IS_BETTER.get(metric, True)

    # Pre-compute color thresholds (used for static PatternFill fallback)
    all_vals = [grid[yi][xi] for yi in range(_N_Y) for xi in range(_N_X)]
    sv = sorted(all_vals, reverse=True)   # highest first
    n  = len(sv)
    top_thresh = sv[max(0, int(n * 0.20) - 1)]
    bot_thresh = sv[min(n - 1, int(n * 0.80))]

    r = 1   # row pointer

    # ── Title block (rows 1–3) ────────────────────────────────────────────────
    ws.row_dimensions[r].height = 28
    title = ws.cell(row=r, column=_COL_A,
                    value=f"SENSITIVITY ANALYSIS \u2014 {m_lbl.upper()}")
    title.font      = _font(15, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"A{r}:G{r}")
    for c_ in range(2, 8):
        ws.cell(row=r, column=c_).fill = _fill(NAVY)
    r += 1

    ws.row_dimensions[r].height = 15
    sub = ws.cell(row=r, column=_COL_A, value=config.project_name)
    sub.font      = _font(10, color=WHITE)
    sub.fill      = _fill(NAVY)
    sub.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"A{r}:G{r}")
    for c_ in range(2, 8):
        ws.cell(row=r, column=c_).fill = _fill(NAVY)
    r += 1

    ws.row_dimensions[r].height = 8
    for c_ in range(1, 8):
        ws.cell(row=r, column=c_).fill = _fill(NAVY)
    r += 1

    # ── Spacer ────────────────────────────────────────────────────────────────
    apply_spacer_row(ws, r); r += 1

    # ── Label rows 5–7: X variable, Y variable, Output Metric ─────────────────
    def _label_row(caption: str, value: str) -> None:
        nonlocal r
        ws.row_dimensions[r].height = 15
        lc = ws.cell(row=r, column=_COL_A, value=caption)
        lc.font      = _font(9, color="808080")
        lc.alignment = Alignment(horizontal="left", vertical="center")
        ws.merge_cells(f"A{r}:B{r}")
        vc = ws.cell(row=r, column=_COL_C, value=value)
        vc.font      = _font(10, bold=True)
        vc.alignment = Alignment(horizontal="left", vertical="center")
        ws.merge_cells(f"C{r}:G{r}")
        r += 1

    _label_row("X-Axis Variable (columns):", x_lbl)
    _label_row("Y-Axis Variable (rows):",    y_lbl)
    _label_row("Output Metric:",             m_lbl)

    # ── Base-case summary row 8 ────────────────────────────────────────────────
    ws.row_dimensions[r].height = 14
    base_val = grid[base_y_idx][base_x_idx]
    bc_lbl   = ws.cell(row=r, column=_COL_A,
                       value=f"Base Case ({_fmt_var_val(sc.x_variable, sc.x_range[base_x_idx])} "
                             f"/ {_fmt_var_val(sc.y_variable, sc.y_range[base_y_idx])}):")
    bc_lbl.font      = _font(9, color="808080")
    bc_lbl.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"A{r}:B{r}")
    bc_val = ws.cell(row=r, column=_COL_C,
                     value=_fmt_metric_val(metric, base_val) + "  (bold border in grid)")
    bc_val.font      = _font(9, bold=True, color="1F4981")
    bc_val.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"C{r}:G{r}")
    r += 1

    # ── Spacer ────────────────────────────────────────────────────────────────
    apply_spacer_row(ws, r); r += 1

    # ── Column header row 10 ──────────────────────────────────────────────────
    # Top-left corner cell: output metric label (per EXCEL_SPEC.md)
    r_col_hdr = r
    ws.row_dimensions[r].height = 22

    corner = ws.cell(row=r, column=_COL_B, value=m_lbl)
    corner.font      = _font(9, bold=True, color=WHITE)
    corner.fill      = _fill(NAVY)
    corner.alignment = Alignment(horizontal="right", vertical="center")

    thin = Side(style="thin", color="FFFFFF")
    for xi, x_val in enumerate(sc.x_range):
        col_idx = _GRID_COLS[xi]
        c = ws.cell(row=r, column=col_idx,
                    value=_fmt_var_val(sc.x_variable, x_val))
        c.font      = _font(10, bold=True, color=WHITE)
        c.fill      = _fill(NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border    = Border(left=thin, right=thin, bottom=thin)
        # Highlight base-case column header
        if xi == base_x_idx:
            c.border = Border(left=Side(style="medium"), right=Side(style="medium"),
                              bottom=Side(style="medium"))
    r += 1

    # ── Grid rows 11–15 ───────────────────────────────────────────────────────
    r_grid_start = r

    medium = Side(style="medium")
    grid_border = Border(left=Side(style="thin"), right=Side(style="thin"),
                         top=Side(style="thin"),  bottom=Side(style="thin"))
    base_border = Border(left=medium, right=medium, top=medium, bottom=medium)

    for yi, y_val in enumerate(sc.y_range):
        ws.row_dimensions[r].height = _DATA_ROW_HT

        # Y-axis label (col B)
        yc = ws.cell(row=r, column=_COL_B,
                     value=_fmt_var_val(sc.y_variable, y_val))
        yc.font      = _font(10, bold=True, color=WHITE)
        yc.fill      = _fill(NAVY)
        yc.alignment = Alignment(horizontal="center", vertical="center")
        # Highlight base-case row label
        if yi == base_y_idx:
            yc.border = Border(left=medium, right=medium,
                               top=medium, bottom=medium)
        else:
            yc.border = Border(left=thin, right=thin, top=thin, bottom=thin)

        for xi in range(_N_X):
            col_idx = _GRID_COLS[xi]
            val     = grid[yi][xi]
            gc      = ws.cell(row=r, column=col_idx, value=val)
            gc.number_format = num_fmt
            gc.font          = _font(10)
            gc.alignment     = Alignment(horizontal="center", vertical="center")

            # Static PatternFill (visible in all PDF/non-Excel contexts)
            gc.fill = _tier_fill(val, top_thresh, bot_thresh, higher_good)

            # Border
            is_base = (yi == base_y_idx and xi == base_x_idx)
            gc.border = base_border if is_base else grid_border

            # Bold font for base case cell
            if is_base:
                gc.font = _font(11, bold=True)

        r += 1

    r_grid_end = r - 1

    # ── Excel ColorScaleRule (overrides static fills in Excel / xlsx viewers) ──
    #    min=red, mid=yellow, max=green (for higher-is-better metrics)
    grid_ref = (f"{get_column_letter(_GRID_COLS[0])}{r_grid_start}:"
                f"{get_column_letter(_GRID_COLS[-1])}{r_grid_end}")
    if higher_good:
        cf_rule = ColorScaleRule(
            start_type="min",        start_color=_CF_LOW_COLOR,
            mid_type="percentile",   mid_value=50,  mid_color=_CF_MID_COLOR,
            end_type="max",          end_color=_CF_HIGH_COLOR,
        )
    else:
        # Invert: low = green, high = red
        cf_rule = ColorScaleRule(
            start_type="min",        start_color=_CF_HIGH_COLOR,
            mid_type="percentile",   mid_value=50,  mid_color=_CF_MID_COLOR,
            end_type="max",          end_color=_CF_LOW_COLOR,
        )
    ws.conditional_formatting.add(grid_ref, cf_rule)

    # ── Spacer + legend ───────────────────────────────────────────────────────
    apply_spacer_row(ws, r); r += 1

    ws.row_dimensions[r].height = 16
    legend = [
        (_COL_B, _FILL_GREEN,  "Best outcomes",          "808080"),
        (_COL_D, _FILL_YELLOW, "Mid outcomes",           "808080"),
        (_COL_F, _FILL_RED,    "Worst outcomes",         "808080"),
    ]
    for col, fill, lbl, fcolor in legend:
        lc = ws.cell(row=r, column=col, value=lbl)
        lc.fill      = fill
        lc.font      = _font(9, color=fcolor)
        lc.alignment = Alignment(horizontal="center", vertical="center")

    note_c = ws.cell(row=r, column=_COL_G, value="Bold border = Base Case")
    note_c.font      = _font(9, bold=True)
    note_c.alignment = Alignment(horizontal="right", vertical="center")
    r += 1

    ws.row_dimensions[r].height = 12
    cf_note = ws.cell(row=r, column=_COL_B,
                      value="Color gradient applies via Excel conditional formatting "
                            "(3-color scale: min=red, median=yellow, max=green)")
    cf_note.font      = _font(8, color="A0A0A0")
    cf_note.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"B{r}:G{r}")


# ── Self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..")))

    from openpyxl import Workbook
    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_config import build_config_tab

    config = ProjectConfig()
    sc     = config.sensitivity
    wb     = Workbook()
    register_styles(wb)
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    build_cover_tab(wb, config)
    build_config_tab(wb, config)

    print(f"Computing 5×5 sensitivity grid ({_N_X * _N_Y} model runs)...")
    print(f"  X-axis: {sc.x_variable}  {sc.x_range}")
    print(f"  Y-axis: {sc.y_variable}  {sc.y_range}")
    print(f"  Metric: {sc.output_metric}")

    base_results = compute_sensitivity_grid(config)
    build_sensitivity_tab(wb, config, base_results)

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_sensitivity.xlsx")
    wb.save(path)
    print(f"\nSaved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws  = wb["Sensitivity"]
    grd = base_results["grid"]
    bxi = base_results["base_x_idx"]
    byi = base_results["base_y_idx"]

    # ── Print full grid ───────────────────────────────────────────────────────
    print(f"\n  {sc.output_metric.upper()} GRID")
    print(f"  {'':>10}", end="")
    for xv in sc.x_range:
        print(f"  {_fmt_var_val(sc.x_variable, xv):>10}", end="")
    print()
    for yi in range(_N_Y):
        y_label = _fmt_var_val(sc.y_variable, sc.y_range[yi])
        prefix  = " ->" if yi == byi else "  "
        print(f"{prefix}{y_label:>10}", end="")
        for xi in range(_N_X):
            val    = grd[yi][xi]
            marker = "*" if xi == bxi else " "
            print(f"  {_fmt_metric_val(sc.output_metric, val):>10}{marker}", end="")
        print()
    print(f"  (-> = base-case row,  * = base-case column)")

    # ── Structural assertions ─────────────────────────────────────────────────
    assert ws.sheet_properties.tabColor.value.upper()[-6:] == _TAB_COLOR.upper(), \
        "Tab color mismatch"

    # Find column header row (contains first x-range value text in col C)
    x0_txt  = _fmt_var_val(sc.x_variable, sc.x_range[0])
    hdr_row = None
    for rr in range(1, ws.max_row + 1):
        if ws.cell(row=rr, column=_GRID_COLS[0]).value == x0_txt:
            hdr_row = rr
            break
    assert hdr_row is not None, f"Header row not found (looking for '{x0_txt}' in col C)"
    print(f"\n  Column header row: {hdr_row}")

    # All 25 grid cells must be numeric with a fill
    for dy in range(_N_Y):
        for dx in range(_N_X):
            cell = ws.cell(row=hdr_row + 1 + dy, column=_GRID_COLS[dx])
            assert isinstance(cell.value, (int, float)), \
                f"Grid[{dy}][{dx}] is not numeric: {cell.value!r}"
            assert cell.fill.patternType == "solid", \
                f"Grid[{dy}][{dx}] missing static fill"
    print("  All 25 cells: numeric values OK  static fills OK")

    # Base-case cell has medium border
    base_cell = ws.cell(row=hdr_row + 1 + byi, column=_GRID_COLS[bxi])
    assert base_cell.border.top.style == "medium", "Base case border not medium"
    assert base_cell.font.bold is True, "Base case cell should be bold"
    print(f"  Base case cell (row {hdr_row+1+byi}, col {_GRID_COLS[bxi]}): "
          f"medium border OK  bold OK  value={_fmt_metric_val(sc.output_metric, base_cell.value)}")

    # Excel ColorScaleRule was added
    assert len(ws.conditional_formatting._cf_rules) > 0, \
        "No conditional formatting rules found"
    print("  Excel ColorScaleRule: added OK")

    # ── Directional variation assertions ──────────────────────────────────────
    # These verify the grid shows sensible economic behavior.

    print("\n  DIRECTIONAL VARIATION:")

    # 1. For price_per_sf (x-axis): higher price → higher metric in each row
    if sc.x_variable == "price_per_sf" and sc.output_metric in (
            "levered_irr", "unlevered_irr", "net_profit", "profit_margin",
            "lp_equity_multiple"):
        monotone_rows = 0
        for yi in range(_N_Y):
            row = grd[yi]
            # Allow one non-monotone step (numerical noise in IRR) but overall trend must hold
            increases = sum(1 for i in range(_N_X - 1) if row[i + 1] > row[i])
            if increases >= _N_X - 2:   # at least 3 of 4 steps must increase
                monotone_rows += 1
        assert monotone_rows >= 4, \
            f"X-axis ({sc.x_variable}): only {monotone_rows}/5 rows show increasing trend"
        print(f"  X-axis ({sc.x_variable}) -> higher = higher {sc.output_metric}: "
              f"{monotone_rows}/5 rows monotone OK")

    # 2. For construction_cost_per_sf (y-axis): higher cost → lower IRR in each column
    if sc.y_variable == "construction_cost_per_sf" and sc.output_metric in (
            "levered_irr", "unlevered_irr", "net_profit", "profit_margin",
            "lp_equity_multiple"):
        monotone_cols = 0
        for xi in range(_N_X):
            col = [grd[yi][xi] for yi in range(_N_Y)]
            decreases = sum(1 for i in range(_N_Y - 1) if col[i + 1] < col[i])
            if decreases >= _N_Y - 2:
                monotone_cols += 1
        assert monotone_cols >= 4, \
            f"Y-axis ({sc.y_variable}): only {monotone_cols}/5 cols show decreasing trend"
        print(f"  Y-axis ({sc.y_variable}) -> higher = lower {sc.output_metric}: "
              f"{monotone_cols}/5 cols monotone OK")

    # 3. Full range: max > min (grid is not flat)
    min_val = min(all_vals := [grd[yi][xi] for yi in range(_N_Y) for xi in range(_N_X)])
    max_val = max(all_vals)
    spread  = max_val - min_val
    assert spread > 0, "Grid is flat — all values identical"
    print(f"  Value range: {_fmt_metric_val(sc.output_metric, min_val)} to "
          f"{_fmt_metric_val(sc.output_metric, max_val)}  "
          f"(spread = {_fmt_metric_val(sc.output_metric, spread)}) OK")

    # 4. Base case grid value matches a fresh run with the same (x_center, y_center) transforms
    #    Note: the grid applies variable overrides (e.g. uniform price_per_sf across all unit types),
    #    so we must reproduce the same transforms here — not run the unmodified config.
    import copy as _copy
    from excel_engine.layers.layer0_project import calculate_layer0 as _l0
    from excel_engine.layers.layer2_senior_debt import calculate_layer2 as _l2
    from excel_engine.layers.layer3_mezz import calculate_layer3 as _l3
    from excel_engine.layers.layer4_waterfall import calculate_layer4 as _l4
    from excel_engine.utils.date_utils import total_model_months as _tmm
    from excel_engine.utils.irr import calculate_irr as _irr
    from api.schemas.project import ProjectConfig as _PC

    def _apply_v(d: dict, variable: str, value: float) -> None:
        for phase in d["phases"]:
            costs  = phase["costs"]
            timing = phase["timing"]
            cl     = phase["financing"]["construction_loan"]
            if variable == "price_per_sf":
                for um in phase["unit_mix"]:
                    um["base_price_per_sf"] = value
            elif variable == "construction_cost_per_sf":
                costs["hard_cost_per_sf"] = value
            elif variable == "land_cost":
                costs["land_cost"] = value
            elif variable == "construction_duration_mo":
                timing["construction_duration_mo"] = int(round(value))
            elif variable == "ltc_pct":
                cl["ltc"] = value
            elif variable == "interest_rate":
                cl["rate"] = value
            elif variable == "presale_pct_required":
                timing["presale_pct_required"] = value
            elif variable == "soft_cost_pct":
                costs["soft_cost_pct"] = value

    bd = config.model_dump()
    _apply_v(bd, sc.x_variable, sc.x_range[bxi])
    _apply_v(bd, sc.y_variable, sc.y_range[byi])
    cfg_chk = _PC.model_validate(bd)
    n_chk   = _tmm(cfg_chk)
    ph_chk  = cfg_chk.phases[0]
    wf_chk  = cfg_chk.waterfall
    l0c = _l0(ph_chk, cfg_chk.model_start_date, n_chk)
    l2c = _l2(l0c, ph_chk, cfg_chk.model_start_date, n_chk)
    l3c = _l3(l2c["levered_free_cash_flow"], ph_chk, cfg_chk.model_start_date, n_chk)
    l4c = _l4(l3c["common_lfcf"], wf_chk, wf_chk.lp_equity_pct, wf_chk.gp_equity_pct)

    if sc.output_metric == "levered_irr":
        expected_base = _irr(l2c["levered_free_cash_flow"])
    elif sc.output_metric == "unlevered_irr":
        expected_base = _irr(l0c["ufcf"])
    elif sc.output_metric == "lp_equity_multiple":
        expected_base = l4c["lp_em"]
    elif sc.output_metric == "net_profit":
        expected_base = l0c["net_profit"]
    elif sc.output_metric == "profit_margin":
        gr = l0c["total_gross_revenue"]
        expected_base = l0c["net_profit"] / gr if gr else 0.0
    else:
        expected_base = None

    if expected_base is not None:
        tol = max(abs(expected_base) * 0.001, 1e-6)   # 0.1% tolerance
        assert abs(grd[byi][bxi] - expected_base) < tol, \
            (f"Base case grid value {_fmt_metric_val(sc.output_metric, grd[byi][bxi])} "
             f"!= transformed single-run {_fmt_metric_val(sc.output_metric, expected_base)}")
        print(f"  Base case value: {_fmt_metric_val(sc.output_metric, grd[byi][bxi])} "
              f"== transformed single-run {_fmt_metric_val(sc.output_metric, expected_base)} OK")

    print("\n  ALL ASSERTIONS PASSED")
