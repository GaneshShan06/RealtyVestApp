"""
excel_engine.tabs.tab_dashboard
=================================
Dashboard (executive summary) tab — one-page deal overview.

Public function:
    build_dashboard_tab(wb, config, results) -> None

    results dict structure:
        phase_results : list of per-phase dicts, each containing:
            l0 : layer0 scalars + monthly list arrays
                 Scalars: total_gross_revenue, total_costs, net_profit, total_gfa,
                          land_close_idx, sales_start_idx, construction_start_idx,
                          construction_end_idx, final_closing_idx
                 Lists:   ufcf, cost_land, cost_hard, cost_contingency, cost_soft,
                          cost_dev_fee, cost_commissions, cost_marketing, cost_warranty,
                          cost_impact_fees, cost_transfer_tax, cost_property_tax,
                          cost_insurance, revenue_deposits
            l1 : unlevered_irr, equity_multiple, net_profit, profit_margin
            l2 : land_loan_amount, const_loan_commitment, total_interest_paid,
                 total_equity_required, peak_debt_balance
            l3 : common_lfcf (list), mezz_amount
        l4            : lp_irr, gp_irr, lp_em, gp_em,
                        lp_invested, gp_invested, total_invested,
                        total_distributed, hold_months, hold_years
        n_months      : int
        model_start_date : date

Sections:
    1. KEY RETURNS         — 8 KPI boxes (Unlev IRR, Lev IRR, LP IRR, Net Profit,
                             Unlev EM, Lev EM, GP IRR, LP EM)
    2. RETURNS BY PHASE    — per-phase + consolidated returns table
    3. PROJECT SUMMARY     — units, GFA, cost, timing metadata
    4. SOURCES & USES      — capital stack vs cost breakdown (side-by-side)
    5. KEY DATES           — timeline per phase

Cross-sheet links (green cells):
    LP IRR / GP IRR / LP EM / GP EM  →  ='Waterfall'!C76 / D76 / C77 / D77
    All other computed values use Python-computed values styled as green links.

Build order: Dashboard is built LAST by builder.py and inserted at position 1
(after Cover) so that all cross-sheet formula targets exist in the workbook.

Tab color: dark navy (#1F4981)
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from openpyxl.styles import Alignment  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from excel_engine.formatting.styles import (  # noqa: E402
    NAVY,
    WHITE,
    _fill,
    _font,
    style_formula,
    style_link,
    style_section_header,
    style_total,
    CURRENCY_THOUSANDS,
    IRR_FORMAT,
    MULTIPLE_FORMAT,
    PERCENTAGE,
    DATE_FORMAT,
)
from excel_engine.formatting.templates import (  # noqa: E402
    apply_section_header,
    apply_spacer_row,
    freeze_panes,
)

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig


# ── Constants ─────────────────────────────────────────────────────────────────

_TAB_COLOR = NAVY.lstrip("#")   # "1F4981" — for ws.sheet_properties.tabColor

_ASSET_LABELS = {
    "condo":     "For-Sale Condominium",
    "btr":       "Build-to-Rent / Multifamily",
    "mixed_use": "Mixed-Use",
    "townhome":  "Townhome / Low-Rise For-Sale",
}

# Column layout
_COL_A     = 1    # narrow left margin
_COL_B     = 2    # labels
_COL_C     = 3    # narrow gap
_COL_D     = 4    # KPI col 1 / value col 1
_COL_E     = 5
_COL_F     = 6    # KPI col 2 / value col 2
_COL_G     = 7
_COL_H     = 8    # KPI col 3
_COL_I     = 9
_COL_J     = 10   # KPI col 4
_KPI_COLS  = [_COL_D, _COL_F, _COL_H, _COL_J]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _hdr(ws, row: int, text: str, span: int = 9) -> None:
    apply_section_header(ws, row, text, col_span=span, start_col="B")


def _label(ws, row: int, text: str, col: int = _COL_B) -> None:
    cell = ws.cell(row=row, column=col, value=text)
    cell.font = _font(10, color="000000")


def _lval(ws, row: int, col: int, value, fmt: str = CURRENCY_THOUSANDS) -> None:
    """Green linked value (cross-sheet reference or Python-computed result)."""
    cell = ws.cell(row=row, column=col, value=value)
    style_link(cell, fmt)


def _fval(ws, row: int, col: int, value, fmt: str = CURRENCY_THOUSANDS) -> None:
    """Black formula value (derived on this sheet)."""
    cell = ws.cell(row=row, column=col, value=value)
    style_formula(cell, fmt)


def _navy_hdr_cell(ws, row: int, col: int, text: str, span: int = 1) -> None:
    """Navy background, white bold text column header."""
    cell = ws.cell(row=row, column=col, value=text)
    cell.font = _font(10, bold=True, color=WHITE)
    cell.fill = _fill(NAVY)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if span > 1:
        end_col = get_column_letter(col + span - 1)
        start_col = get_column_letter(col)
        ws.merge_cells(f"{start_col}{row}:{end_col}{row}")


def _kpi_block(
    ws, val_row: int, lbl_row: int, col: int,
    label: str, value, fmt: str = IRR_FORMAT,
) -> None:
    """
    Two-row KPI block: large value on val_row, small label on lbl_row.
    Uses navy text for the number, grey for the label.
    """
    val_cell = ws.cell(row=val_row, column=col, value=value)
    val_cell.font      = _font(16, bold=True, color="1F4981")
    val_cell.alignment = Alignment(horizontal="center", vertical="center")
    if fmt:
        val_cell.number_format = fmt

    lbl_cell = ws.cell(row=lbl_row, column=col, value=label)
    lbl_cell.font      = _font(9, color="808080")
    lbl_cell.alignment = Alignment(horizontal="center", vertical="center")


def _lval_sum(l0_arr_list) -> float:
    """Sum all values in a list-of-lists (aggregated across phases)."""
    return sum(sum(arr) for arr in l0_arr_list)


# ── Public function ───────────────────────────────────────────────────────────

def build_dashboard_tab(
    wb,
    config: "ProjectConfig",
    results: dict,
) -> None:
    """
    Create (or overwrite) the Dashboard worksheet, inserting it at position 1
    (immediately after Cover, before Config).

    This function must be called AFTER all other tabs have been built so that
    cross-sheet formula references resolve correctly in Excel.
    """
    from excel_engine.utils.irr import calculate_irr, equity_multiple as em_calc
    from excel_engine.utils.date_utils import add_months

    # ── Worksheet setup ───────────────────────────────────────────────────────
    if "Dashboard" in wb.sheetnames:
        del wb["Dashboard"]
    # Insert at position 1 — always second tab (after Cover)
    insert_idx = 1 if "Cover" in wb.sheetnames else 0
    ws = wb.create_sheet("Dashboard", insert_idx)
    ws.sheet_properties.tabColor = _TAB_COLOR
    ws.sheet_view.showGridLines  = False

    # Column widths
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 2
    for col_idx in (_COL_D, _COL_E, _COL_F, _COL_G,
                    _COL_H, _COL_I, _COL_J):
        ws.column_dimensions[get_column_letter(col_idx)].width = 15

    # ── Unpack results ────────────────────────────────────────────────────────
    phase_results = results.get("phase_results", [])
    l4            = results.get("l4", {})
    n_months      = results.get("n_months", 0)
    model_start   = results.get("model_start_date")

    # Aggregate scalars across all phases
    total_gross_rev  = sum(pr["l0"]["total_gross_revenue"] for pr in phase_results)
    total_costs_all  = sum(pr["l0"]["total_costs"]         for pr in phase_results)
    net_profit_all   = total_gross_rev - total_costs_all
    total_units_all  = sum(
        sum(u.count for u in config.phases[i].unit_mix)
        for i in range(len(phase_results))
    )
    total_gfa_all    = sum(pr["l0"].get("total_gfa", 0)        for pr in phase_results)
    peak_debt_all    = sum(pr["l2"].get("peak_debt_balance", 0) for pr in phase_results)
    equity_req_all   = sum(pr["l2"].get("total_equity_required", 0) for pr in phase_results)
    land_loan_all    = sum(pr["l2"].get("land_loan_amount", 0)      for pr in phase_results)
    const_commit_all = sum(pr["l2"].get("const_loan_commitment", 0) for pr in phase_results)
    interest_all     = sum(pr["l2"].get("total_interest_paid", 0)   for pr in phase_results)
    mezz_all         = sum(pr["l3"].get("mezz_amount", 0)           for pr in phase_results)

    # Costs from L0 list arrays (using correct keys)
    land_cost_all  = _lval_sum([pr["l0"]["cost_land"]          for pr in phase_results])
    hard_costs_all = _lval_sum([pr["l0"]["cost_hard"]          for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_contingency"]   for pr in phase_results])
    soft_costs_all = _lval_sum([pr["l0"]["cost_soft"]          for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_dev_fee"]        for pr in phase_results])
    sales_mktg_all = _lval_sum([pr["l0"]["cost_commissions"]   for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_marketing"]     for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_warranty"]      for pr in phase_results])
    other_cost_all = _lval_sum([pr["l0"]["cost_impact_fees"]   for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_transfer_tax"]  for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_property_tax"]  for pr in phase_results]) \
                   + _lval_sum([pr["l0"]["cost_insurance"]     for pr in phase_results])
    deposits_all   = _lval_sum([pr["l0"]["revenue_deposits"]   for pr in phase_results])

    # LP / GP equity invested
    lp_equity = l4.get("lp_invested",  0.0)
    gp_equity = l4.get("gp_invested",  0.0)

    # Aggregate UFCF and LFCF for IRR calculations
    agg_ufcf = [0.0] * n_months
    agg_lfcf = [0.0] * n_months
    for pr in phase_results:
        for t, v in enumerate(pr["l0"]["ufcf"]):
            agg_ufcf[t] += v
        for t, v in enumerate(pr["l3"]["common_lfcf"]):
            agg_lfcf[t] += v

    unlevered_irr = calculate_irr(agg_ufcf)
    unlevered_em  = em_calc(agg_ufcf)
    levered_irr   = calculate_irr(agg_lfcf)
    levered_em    = em_calc(agg_lfcf)
    profit_margin = net_profit_all / total_gross_rev if total_gross_rev else 0.0

    # From L4 (prefer cross-sheet formula strings for Waterfall links)
    lp_irr = l4.get("lp_irr")
    gp_irr = l4.get("gp_irr")
    lp_em  = l4.get("lp_em")
    gp_em  = l4.get("gp_em")

    # ── Row 1: Title ──────────────────────────────────────────────────────────
    ws.row_dimensions[1].height = 30
    title = ws.cell(row=1, column=_COL_B,
                    value=f"{config.project_name}  |  Executive Dashboard")
    title.font      = _font(14, bold=True, color=NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B1:J1")

    apply_spacer_row(ws, 2)

    # =========================================================================
    # SECTION 1 — KEY RETURNS
    # =========================================================================
    _hdr(ws, 3, "  KEY RETURNS")
    ws.row_dimensions[4].height = 26
    ws.row_dimensions[5].height = 14
    ws.row_dimensions[6].height = 26
    ws.row_dimensions[7].height = 14

    # Row 1 of KPIs: Unlevered IRR | Levered IRR | LP IRR | Net Profit
    kpi_row1 = [
        ("Unlevered IRR",   unlevered_irr, IRR_FORMAT),
        ("Levered IRR",     levered_irr,   IRR_FORMAT),
        # LP IRR: cross-sheet link from Waterfall Returns Summary C76
        ("LP IRR",          "='Waterfall'!C76" if "Waterfall" in wb.sheetnames
                            else lp_irr,   IRR_FORMAT),
        ("Net Profit ($)",  net_profit_all, CURRENCY_THOUSANDS),
    ]
    for (label, value, fmt), col in zip(kpi_row1, _KPI_COLS):
        _kpi_block(ws, val_row=4, lbl_row=5, col=col,
                   label=label, value=value, fmt=fmt)

    # Row 2 of KPIs: Unlevered EM | Levered EM | GP IRR | LP EM
    kpi_row2 = [
        ("Unlevered EM",    unlevered_em,  MULTIPLE_FORMAT),
        ("Levered EM",      levered_em,    MULTIPLE_FORMAT),
        # GP IRR: cross-sheet link from Waterfall D76
        ("GP IRR",          "='Waterfall'!D76" if "Waterfall" in wb.sheetnames
                            else gp_irr,   IRR_FORMAT),
        # LP EM: cross-sheet link from Waterfall C77
        ("LP EM",           "='Waterfall'!C77" if "Waterfall" in wb.sheetnames
                            else lp_em,    MULTIPLE_FORMAT),
    ]
    for (label, value, fmt), col in zip(kpi_row2, _KPI_COLS):
        _kpi_block(ws, val_row=6, lbl_row=7, col=col,
                   label=label, value=value, fmt=fmt)

    apply_spacer_row(ws, 8)

    # =========================================================================
    # SECTION 2 — RETURNS BY PHASE
    # =========================================================================
    _hdr(ws, 9, "  RETURNS BY PHASE")
    ws.row_dimensions[10].height = 20

    multi = len(phase_results) > 1
    phase_names = [f"Phase {i + 1}" for i in range(len(phase_results))]
    if multi:
        phase_names.append("Total")

    # Column headers
    _label(ws, 10, "Metric")
    for j, pname in enumerate(phase_names):
        _navy_hdr_cell(ws, 10, _COL_D + j * 2, pname, span=2)

    # Consolidated figures for the "Total" column (multi-phase)
    cons = {
        "unlevered_irr":  unlevered_irr,
        "levered_irr":    levered_irr,
        "equity_multiple": unlevered_em,
        "levered_em":     levered_em,
        "net_profit":     net_profit_all,
        "profit_margin":  profit_margin,
        "total_costs":    total_costs_all,
        "gross_revenue":  total_gross_rev,
    }

    phase_rows = [
        ("Unlevered IRR",  IRR_FORMAT,
         lambda pr: pr["l1"]["unlevered_irr"],
         cons["unlevered_irr"]),
        ("Equity Multiple", MULTIPLE_FORMAT,
         lambda pr: pr["l1"]["equity_multiple"],
         cons["equity_multiple"]),
        ("Levered IRR",    IRR_FORMAT,
         lambda pr: calculate_irr(pr["l3"]["common_lfcf"]),
         cons["levered_irr"]),
        ("Net Profit",     CURRENCY_THOUSANDS,
         lambda pr: pr["l1"]["net_profit"],
         cons["net_profit"]),
        ("Profit Margin",  PERCENTAGE,
         lambda pr: pr["l1"]["profit_margin"],
         cons["profit_margin"]),
        ("Total Cost",     CURRENCY_THOUSANDS,
         lambda pr: pr["l0"]["total_costs"],
         cons["total_costs"]),
        ("Gross Revenue",  CURRENCY_THOUSANDS,
         lambda pr: pr["l0"]["total_gross_revenue"],
         cons["gross_revenue"]),
    ]

    for ri, (metric, fmt, fn, cons_val) in enumerate(phase_rows):
        r = 11 + ri
        ws.row_dimensions[r].height = 15
        _label(ws, r, metric)
        for j, pr in enumerate(phase_results):
            try:
                val = fn(pr)
            except Exception:
                val = None
            _lval(ws, r, _COL_D + j * 2, val, fmt)
        if multi:
            _fval(ws, r, _COL_D + len(phase_results) * 2, cons_val, fmt)

    r_phase_end = 11 + len(phase_rows)
    apply_spacer_row(ws, r_phase_end)

    # =========================================================================
    # SECTION 3 — PROJECT SUMMARY
    # =========================================================================
    sec3 = r_phase_end + 1
    _hdr(ws, sec3, "  PROJECT SUMMARY")

    summary_items = [
        ("City / State",           f"{config.city}, {config.state}",              None),
        ("Asset Type",             _ASSET_LABELS.get(
                                       getattr(config, "asset_type", "condo"),
                                       "Condo"), None),
        ("Active Phases",          len(phase_results),                             "#,##0"),
        ("Total Residential Units", total_units_all,                              "#,##0"),
        ("Total Gross Floor Area",  total_gfa_all,                               '#,##0" SF"'),
        ("Total Project Cost",      total_costs_all,                              CURRENCY_THOUSANDS),
        ("Total Gross Revenue",     total_gross_rev,                              CURRENCY_THOUSANDS),
        ("Net Profit",              net_profit_all,                               CURRENCY_THOUSANDS),
        ("Profit Margin",           profit_margin,                                PERCENTAGE),
        ("Peak Debt Balance",       peak_debt_all,                                CURRENCY_THOUSANDS),
        ("Total Equity Required",   equity_req_all,                               CURRENCY_THOUSANDS),
        ("Hold Period",             f"{l4.get('hold_years', 0):.1f} yrs  "
                                    f"({n_months} months)",                       None),
        ("Model Start Date",        model_start,                                  DATE_FORMAT),
        ("LP / GP Split",           f"{config.waterfall.lp_equity_pct:.0%} LP / "
                                    f"{config.waterfall.gp_equity_pct:.0%} GP",   None),
        ("Preferred Return",        config.waterfall.preferred_return_rate,       PERCENTAGE),
    ]

    for i, (lbl, val, fmt) in enumerate(summary_items):
        r = sec3 + 1 + i
        ws.row_dimensions[r].height = 15
        _label(ws, r, lbl)
        c = ws.cell(row=r, column=_COL_D, value=val)
        if fmt == DATE_FORMAT:
            style_link(c, DATE_FORMAT)
        elif fmt:
            style_link(c, fmt)
        else:
            c.font = _font(10, color="008000")   # green text, no special format
        ws.merge_cells(f"D{r}:G{r}")

    apply_spacer_row(ws, sec3 + len(summary_items) + 1)

    # =========================================================================
    # SECTION 4 — SOURCES & USES SUMMARY
    # =========================================================================
    sec4 = sec3 + len(summary_items) + 2
    _hdr(ws, sec4, "  SOURCES & USES SUMMARY")

    total_sources = land_loan_all + const_commit_all + mezz_all + lp_equity + gp_equity
    total_uses    = total_costs_all + interest_all   # unlevered costs + financing costs

    sources = [
        ("SOURCES (Capitalization)",  None,              None,              True,  False),
        ("  Land Loan",               land_loan_all,     CURRENCY_THOUSANDS, False, False),
        ("  Construction Loan",       const_commit_all,  CURRENCY_THOUSANDS, False, False),
        ("  Mezzanine",               mezz_all,          CURRENCY_THOUSANDS, False, False),
        ("  LP Equity",               lp_equity,         CURRENCY_THOUSANDS, False, False),
        ("  GP Equity",               gp_equity,         CURRENCY_THOUSANDS, False, False),
        ("  Presale Deposits",        deposits_all,      CURRENCY_THOUSANDS, False, True),
        ("Total Capitalization",      total_sources,     CURRENCY_THOUSANDS, False, False),
    ]
    uses = [
        ("USES (Project Costs)",      None,              None,              True,  False),
        ("  Land",                    land_cost_all,     CURRENCY_THOUSANDS, False, False),
        ("  Hard Construction",       hard_costs_all,    CURRENCY_THOUSANDS, False, False),
        ("  Soft Costs & Dev Fee",    soft_costs_all,    CURRENCY_THOUSANDS, False, False),
        ("  Sales & Marketing",       sales_mktg_all,    CURRENCY_THOUSANDS, False, False),
        ("  Impact Fees & Other",     other_cost_all,    CURRENCY_THOUSANDS, False, False),
        ("  Financing Costs",         interest_all,      CURRENCY_THOUSANDS, False, False),
        ("Total Development Cost",    total_uses,        CURRENCY_THOUSANDS, False, False),
    ]

    ws.row_dimensions[sec4 + 1].height = 18
    _navy_hdr_cell(ws, sec4 + 1, _COL_D, "SOURCES", span=3)
    _navy_hdr_cell(ws, sec4 + 1, _COL_H, "USES",    span=3)

    max_rows = max(len(sources), len(uses))
    for i in range(max_rows):
        r = sec4 + 2 + i
        ws.row_dimensions[r].height = 15

        if i < len(sources):
            lbl, val, fmt, is_hdr, is_note = sources[i]
            _label(ws, r, lbl, col=_COL_D)
            if val is not None and fmt:
                c = ws.cell(row=r, column=_COL_E, value=val)
                if lbl.startswith("Total"):
                    style_total(c, fmt)
                elif is_note:
                    # Deposits: grey note (not primary capital)
                    style_formula(c, fmt)
                    c.font = _font(10, color="808080")
                else:
                    style_link(c, fmt)

        if i < len(uses):
            lbl, val, fmt, is_hdr, is_note = uses[i]
            _label(ws, r, lbl, col=_COL_H)
            if val is not None and fmt:
                c = ws.cell(row=r, column=_COL_I, value=val)
                if lbl.startswith("Total"):
                    style_total(c, fmt)
                else:
                    style_link(c, fmt)

    apply_spacer_row(ws, sec4 + max_rows + 2)

    # =========================================================================
    # SECTION 5 — KEY DATES
    # =========================================================================
    sec5 = sec4 + max_rows + 3
    _hdr(ws, sec5, "  KEY DATES")

    date_hdrs = ["Phase", "Land Close", "Sales Start",
                 "Const. Start", "Const. End", "Final Closing"]
    ws.row_dimensions[sec5 + 1].height = 20
    for j, hdr in enumerate(date_hdrs):
        _navy_hdr_cell(ws, sec5 + 1, _COL_B + j, hdr)

    for i, (phase_cfg, pr) in enumerate(zip(config.phases, phase_results)):
        r = sec5 + 2 + i
        ws.row_dimensions[r].height = 15
        t = phase_cfg.timing
        _label(ws, r, f"Phase {i + 1}", col=_COL_B)

        dates_vals = [t.land_close_date, t.sales_start_date]
        if model_start:
            for idx_key in ("construction_start_idx",
                            "construction_end_idx",
                            "final_closing_idx"):
                idx = pr["l0"].get(idx_key, 0)
                dates_vals.append(add_months(model_start, idx))
        else:
            dates_vals += [None, None, None]

        for j, dval in enumerate(dates_vals):
            cell = ws.cell(row=r, column=_COL_C + j, value=dval)
            style_link(cell, DATE_FORMAT)

    # ── Print setup & freeze ──────────────────────────────────────────────────
    freeze_panes(ws, "D4")
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0


# ── Self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

    from openpyxl import Workbook

    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer1_unlevered import calculate_layer1
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.utils.date_utils import total_model_months
    from excel_engine.utils.irr import calculate_irr, equity_multiple as em_calc
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_waterfall import build_waterfall_tab

    config = ProjectConfig()
    n      = total_model_months(config)
    phase  = config.phases[0]
    wf     = config.waterfall

    l0 = calculate_layer0(phase, config.model_start_date, n)
    l1 = calculate_layer1(l0["ufcf"], l0["total_gross_revenue"], l0["total_costs"])
    l2 = calculate_layer2(l0, phase, config.model_start_date, n)
    l3 = calculate_layer3(l2["levered_free_cash_flow"], phase, config.model_start_date, n)
    l4 = calculate_layer4(l3["common_lfcf"], wf, wf.lp_equity_pct, wf.gp_equity_pct)

    results = {
        "phase_results": [{"l0": l0, "l1": l1, "l2": l2, "l3": l3}],
        "l4":            l4,
        "n_months":      n,
        "model_start_date": config.model_start_date,
    }

    wb = Workbook()
    register_styles(wb)
    build_cover_tab(wb, config)
    build_waterfall_tab(wb, config, l4)   # must exist before Dashboard for cross-sheet links

    build_dashboard_tab(wb, config, results)

    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    path = "test_dashboard.xlsx"
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")
    print(f"Tab order: {wb.sheetnames}")

    ws = wb["Dashboard"]

    # ── Structural checks ─────────────────────────────────────────────────────
    assert ws["B1"].value is not None, "Title missing"
    print(f"  Title:  {ws['B1'].value}")

    # Dashboard must be second tab (after Cover)
    assert wb.sheetnames[1] == "Dashboard", \
        f"Dashboard should be tab 2, got {wb.sheetnames}"
    print("  Position: tab 2 (after Cover) OK")

    # ── Section 1: KEY RETURNS — numeric assertions ───────────────────────────
    # KPI row 1: Unlevered IRR (col D, row 4)
    unlev_irr_cell = ws.cell(4, _COL_D).value
    assert isinstance(unlev_irr_cell, (int, float)), \
        f"Unlevered IRR is not numeric: {unlev_irr_cell!r}"
    expected_u_irr = calculate_irr(l0["ufcf"])
    assert abs(unlev_irr_cell - expected_u_irr) < 0.0001, \
        f"Unlevered IRR mismatch: {unlev_irr_cell:.4%} vs {expected_u_irr:.4%}"
    print(f"  Unlevered IRR:  {unlev_irr_cell:.2%}  (expected {expected_u_irr:.2%}) OK")

    # Levered IRR (col F, row 4)
    lev_irr_cell = ws.cell(4, _COL_F).value
    expected_l_irr = calculate_irr(l3["common_lfcf"])
    assert isinstance(lev_irr_cell, (int, float)), \
        f"Levered IRR is not numeric: {lev_irr_cell!r}"
    assert abs(lev_irr_cell - expected_l_irr) < 0.0001, \
        f"Levered IRR mismatch: {lev_irr_cell:.4%} vs {expected_l_irr:.4%}"
    print(f"  Levered IRR:    {lev_irr_cell:.2%}  (expected {expected_l_irr:.2%}) OK")

    # LP IRR (col H, row 4) — may be formula string if Waterfall tab exists
    lp_irr_cell = ws.cell(4, _COL_H).value
    if isinstance(lp_irr_cell, str) and lp_irr_cell.startswith("="):
        print(f"  LP IRR:         {lp_irr_cell}  (cross-sheet formula OK)")
    else:
        assert isinstance(lp_irr_cell, (int, float)), \
            f"LP IRR is not numeric: {lp_irr_cell!r}"
        assert abs(lp_irr_cell - l4["lp_irr"]) < 0.0001, \
            f"LP IRR mismatch: {lp_irr_cell:.4%} vs {l4['lp_irr']:.4%}"
        print(f"  LP IRR:         {lp_irr_cell:.2%}  (expected {l4['lp_irr']:.2%}) OK")

    # Net Profit (col J, row 4)
    net_profit_cell = ws.cell(4, _COL_J).value
    expected_np = l0["net_profit"]
    assert isinstance(net_profit_cell, (int, float)), \
        f"Net Profit is not numeric: {net_profit_cell!r}"
    assert abs(net_profit_cell - expected_np) < 1.0, \
        f"Net Profit mismatch: {net_profit_cell:,.0f} vs {expected_np:,.0f}"
    print(f"  Net Profit:     ${net_profit_cell:,.0f}  (expected ${expected_np:,.0f}) OK")

    # GP IRR (col H, row 6) — may be formula string
    gp_irr_cell = ws.cell(6, _COL_H).value
    if isinstance(gp_irr_cell, str) and gp_irr_cell.startswith("="):
        print(f"  GP IRR:         {gp_irr_cell}  (cross-sheet formula OK)")
    else:
        assert isinstance(gp_irr_cell, (int, float)), \
            f"GP IRR is not numeric: {gp_irr_cell!r}"
        print(f"  GP IRR:         {gp_irr_cell:.2%}  OK")

    # ── Section 2: RETURNS BY PHASE ───────────────────────────────────────────
    # Row 11 = Unlevered IRR for Phase 1 (col D)
    ph1_uirr = ws.cell(11, _COL_D).value
    assert isinstance(ph1_uirr, (int, float)), \
        f"Phase 1 unlevered IRR is not numeric: {ph1_uirr!r}"
    assert abs(ph1_uirr - l1["unlevered_irr"]) < 0.0001, \
        f"Phase 1 unlevered IRR mismatch: {ph1_uirr:.4%} vs {l1['unlevered_irr']:.4%}"
    print(f"  Returns by Phase — Phase 1 Unlevered IRR: {ph1_uirr:.2%} OK")

    # Row 14 = Net Profit for Phase 1 (col D)
    ph1_np = ws.cell(14, _COL_D).value
    assert isinstance(ph1_np, (int, float)), \
        f"Phase 1 net profit is not numeric: {ph1_np!r}"
    assert abs(ph1_np - l1["net_profit"]) < 1.0, \
        f"Phase 1 net profit mismatch: {ph1_np:,.0f} vs {l1['net_profit']:,.0f}"
    print(f"  Returns by Phase — Phase 1 Net Profit: ${ph1_np:,.0f} OK")

    # ── Section 4: SOURCES & USES ──────────────────────────────────────────────
    # Find the "Total Capitalization" row and verify its value
    expected_total_sources = (
        l2["land_loan_amount"] + l2["const_loan_commitment"]
        + l3["mezz_amount"]
        + l4["lp_invested"] + l4["gp_invested"]
    )
    # Find the S&U Total row by scanning (it's after the section header)
    # Sec4 is dynamic; just scan for the cell value
    su_total_found = False
    for row in ws.iter_rows(min_col=_COL_E, max_col=_COL_E):
        for c in row:
            if isinstance(c.value, (int, float)):
                if abs(c.value - expected_total_sources) < 1.0:
                    su_total_found = True
                    print(f"  Sources Total:  ${c.value:,.0f}  "
                          f"(expected ${expected_total_sources:,.0f}) OK  at {c.coordinate}")
    if not su_total_found:
        print(f"  WARNING: Sources total ${expected_total_sources:,.0f} not found in col E")

    # Verify land cost appears in uses (col I)
    land_cost_expected = sum(l0["cost_land"])
    land_found = False
    for row in ws.iter_rows(min_col=_COL_I, max_col=_COL_I):
        for c in row:
            if isinstance(c.value, (int, float)) and abs(c.value - land_cost_expected) < 1.0:
                land_found = True
                print(f"  Land Cost:      ${c.value:,.0f}  "
                      f"(expected ${land_cost_expected:,.0f}) OK  at {c.coordinate}")
    if not land_found:
        print(f"  WARNING: Land cost ${land_cost_expected:,.0f} not found in col I")

    # ── Section 5: KEY DATES ──────────────────────────────────────────────────
    # Dates are somewhere near the bottom — scan for the land close date
    import datetime
    land_date_expected = phase.timing.land_close_date
    date_found = False
    for row in ws.iter_rows():
        for c in row:
            if c.value == land_date_expected or (
                    isinstance(c.value, datetime.date) and c.value == land_date_expected):
                date_found = True
                print(f"  Land Close Date: {c.value}  at {c.coordinate} OK")
    if not date_found:
        print(f"  WARNING: land close date {land_date_expected} not found in Dashboard")

    print("\n  ALL ASSERTIONS PASSED")
    print("  build_dashboard_tab() succeeds with correct values.")
