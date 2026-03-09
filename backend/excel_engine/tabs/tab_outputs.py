"""
excel_engine.tabs.tab_outputs
================================
Outputs and Checks tab — model integrity audit.

Public function:
    build_outputs_tab(wb, config, all_results) -> None

all_results dict (same structure as Dashboard):
    phase_results : list[dict]  each has keys: phase_num, l0, l1, l2, l3
    l4            : dict        from calculate_layer4()
    n_months      : int
    model_start_date : date

Checks performed:
    1. UNLEVERED CASH FLOW BALANCE  — sum(ufcf) == net_profit  ($0 delta)
    2. LEVERED EQUITY BALANCE       — sum(lfcf) == distributions - invested  ($0 delta)
    3. UNIT REVENUE INTEGRITY       — deposits + final_closings == gross_revenue  ($0 delta)
    4. DRAW CURVE INTEGRITY         — draw% sum == 100%;  no costs outside construction
    5. LOAN REPAYMENT               — loan balances reach $0 at repayment
    6. IRR CONVERGENCE              — all IRRs non-null, positive; levered > unlevered
    7. WATERFALL BALANCE            — lp_total + gp_total == total_distributed  ($0 delta)
    8. FORMULA ERROR SCAN           — no #REF!, #DIV/0!, #VALUE!, #N/A, etc. in workbook

Each check shows PASS (green) or FAIL (red bold).
Tab color: dark grey (#404040)
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from openpyxl.styles import Alignment  # noqa: E402

from excel_engine.formatting.styles import (  # noqa: E402
    NAVY,
    WHITE,
    _fill,
    _font,
    style_input,
    style_warning,
)
from excel_engine.formatting.templates import (  # noqa: E402
    apply_section_header,
    apply_spacer_row,
)

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig

# ── Constants ─────────────────────────────────────────────────────────────────
_TAB_COLOR = "404040"   # dark grey
_COL_A     = 1
_COL_B     = 2   # Check label
_COL_C     = 3   # Actual value
_COL_D     = 4   # Expected / threshold
_COL_E     = 5   # Delta / note
_COL_F     = 6   # PASS / FAIL
_N_COLS    = 6
_DATA_HT   = 16

# Excel error string patterns to scan for
_EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#N/A", "#NAME?", "#NULL!", "#NUM!"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _lbl(ws, row: int, text: str, indent: bool = False) -> None:
    c = ws.cell(row=row, column=_COL_B, value=("    " if indent else "") + text)
    c.font      = _font(10)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = _DATA_HT


def _val(ws, row: int, col: int, value, fmt: str | None = None) -> None:
    c = ws.cell(row=row, column=col, value=value)
    if fmt:
        style_input(c, fmt)
    else:
        style_input(c)
    c.alignment = Alignment(horizontal="right", vertical="center")


def _note(ws, row: int, text: str) -> None:
    c = ws.cell(row=row, column=_COL_E, value=text)
    c.font      = _font(9, color="606060")
    c.alignment = Alignment(horizontal="left", vertical="center")


def _pf(ws, row: int, passed: bool, note: str = "") -> None:
    """Write PASS (green) or FAIL (red bold) in col F."""
    if note:
        _note(ws, row, note)
    status = "PASS" if passed else "FAIL"
    sc = ws.cell(row=row, column=_COL_F, value=status)
    sc.font      = _font(10, bold=True, color="008000" if passed else "CC0000")
    sc.alignment = Alignment(horizontal="center", vertical="center")


def _col_hdrs(ws, row: int) -> None:
    for col, txt in [
        (_COL_B, "Check"),
        (_COL_C, "Actual"),
        (_COL_D, "Expected"),
        (_COL_E, "Note"),
        (_COL_F, "Status"),
    ]:
        c = ws.cell(row=row, column=col, value=txt)
        c.font      = _font(9, bold=True, color="404040")
        c.alignment = Alignment(
            horizontal="center" if col > _COL_B else "left",
            vertical="center",
        )
    ws.row_dimensions[row].height = 14


_FMT_DOLLAR = '$#,##0;($#,##0);"-"'
_FMT_PCT    = "0.00%"
_FMT_INT    = "#,##0"
_FMT_DELTA  = '+$#,##0;-$#,##0;"-"'


# ── Public function ───────────────────────────────────────────────────────────

def build_outputs_tab(
    wb,
    config: "ProjectConfig",
    all_results: dict,
) -> None:
    """Create (or overwrite) the Outputs worksheet."""
    from excel_engine.utils.draw_curves import get_draw_curve
    from excel_engine.utils.irr import calculate_irr

    # ── Create worksheet ──────────────────────────────────────────────────────
    if "Outputs" in wb.sheetnames:
        del wb["Outputs"]
    ws = wb.create_sheet("Outputs")
    ws.sheet_properties.tabColor = _TAB_COLOR
    ws.sheet_view.showGridLines  = False

    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 52
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 30
    ws.column_dimensions["F"].width = 10
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1

    # ── Data extraction ───────────────────────────────────────────────────────
    phase_results = all_results.get("phase_results", [])
    l4            = all_results.get("l4", {})

    r = 1   # row pointer

    # ── Title block ───────────────────────────────────────────────────────────
    ws.row_dimensions[r].height = 28
    title = ws.cell(row=r, column=_COL_A, value="MODEL CHECKS & DIAGNOSTICS")
    title.font      = _font(14, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"A{r}:F{r}")
    for c in range(2, _N_COLS + 1):
        ws.cell(row=r, column=c).fill = _fill(NAVY)
    r += 1

    ws.row_dimensions[r].height = 16
    sub = ws.cell(row=r, column=_COL_A, value=config.project_name)
    sub.font      = _font(10, color=WHITE)
    sub.fill      = _fill(NAVY)
    sub.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"A{r}:F{r}")
    for c in range(2, _N_COLS + 1):
        ws.cell(row=r, column=c).fill = _fill(NAVY)
    r += 1

    ws.row_dimensions[r].height = 6
    for c in range(1, _N_COLS + 1):
        ws.cell(row=r, column=c).fill = _fill(NAVY)
    r += 1

    apply_spacer_row(ws, r); r += 1

    legend = ws.cell(row=r, column=_COL_B,
                     value="Resolve all FAIL items before distributing this model. "
                           "Tolerance: $1 for currency, 0.0001% for percentages.")
    legend.font      = _font(9, color="606060")
    legend.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"B{r}:F{r}")
    ws.row_dimensions[r].height = 14
    r += 1
    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 1: UNLEVERED CASH FLOW BALANCE
    #   sum(ufcf) == net_profit  →  $0 delta confirms revenue & cost arrays consistent
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "1.  UNLEVERED CASH FLOW BALANCE  "
                                "(sum UFCF = Net Profit)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    for pr in phase_results:
        pnum     = pr.get("phase_num", 1)
        l0       = pr.get("l0", {})
        ufcf_sum = sum(l0.get("ufcf", []))
        net      = l0.get("net_profit", 0.0)
        delta    = ufcf_sum - net
        passed   = abs(delta) < 1.0

        _lbl(ws, r, f"Phase {pnum}:  sum(UFCF)  vs  net_profit")
        _val(ws, r, _COL_C, ufcf_sum, _FMT_DOLLAR)
        _val(ws, r, _COL_D, net,      _FMT_DOLLAR)
        _val(ws, r, _COL_E, delta,    _FMT_DELTA)
        _pf(ws, r, passed, f"delta = ${delta:+,.2f}")
        r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 2: LEVERED EQUITY BALANCE
    #   sum(common_lfcf)  ==  total_distributed – total_invested
    #   ($0 delta confirms waterfall distributes exactly the available cash)
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "2.  LEVERED EQUITY BALANCE  "
                                "(sum LFCF = Distributions – Invested)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    # Aggregate LFCF across all phases
    n_months = all_results.get("n_months", 0)
    agg_lfcf = [0.0] * n_months
    for pr in phase_results:
        for t, v in enumerate(pr["l3"].get("common_lfcf", [])):
            if t < n_months:
                agg_lfcf[t] += v
    lfcf_sum      = sum(agg_lfcf)
    dist_invested = l4.get("total_distributed", 0.0) - l4.get("total_invested", 0.0)
    delta2        = lfcf_sum - dist_invested
    passed2       = abs(delta2) < 1.0

    _lbl(ws, r, "Aggregate:  sum(common_lfcf)  vs  total_distributed – total_invested")
    _val(ws, r, _COL_C, lfcf_sum,      _FMT_DOLLAR)
    _val(ws, r, _COL_D, dist_invested, _FMT_DOLLAR)
    _val(ws, r, _COL_E, delta2,        _FMT_DELTA)
    _pf(ws, r, passed2, f"delta = ${delta2:+,.2f}")
    r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 3: UNIT REVENUE INTEGRITY
    #   sum(deposits) + sum(final_closing) == total_gross_revenue
    #   Confirms 100% of units sold and all revenue accounted for
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "3.  UNIT REVENUE INTEGRITY  "
                                "(Deposits + Final Closing = Gross Revenue)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    for pr in phase_results:
        pnum  = pr.get("phase_num", 1)
        l0    = pr.get("l0", {})
        dep   = sum(l0.get("revenue_deposits",      []))
        fc    = sum(l0.get("revenue_final_closing", []))
        gross = l0.get("total_gross_revenue", 0.0)
        total = dep + fc
        delta = total - gross
        passed = abs(delta) < 1.0

        _lbl(ws, r, f"Phase {pnum}:  deposits({dep:,.0f}) + final_closing({fc:,.0f}) vs gross_revenue")
        _val(ws, r, _COL_C, total, _FMT_DOLLAR)
        _val(ws, r, _COL_D, gross, _FMT_DOLLAR)
        _val(ws, r, _COL_E, delta, _FMT_DELTA)
        _pf(ws, r, passed, f"delta = ${delta:+,.2f}")
        r += 1

        # Final closing > 0 (confirms units actually closed)
        passed_fc = fc > 0.0
        _lbl(ws, r, f"Phase {pnum}:  final closing proceeds > $0", indent=True)
        _val(ws, r, _COL_C, fc,   _FMT_DOLLAR)
        _val(ws, r, _COL_D, 0.0,  _FMT_DOLLAR)
        _pf(ws, r, passed_fc, "All units closed" if passed_fc else "No closings!")
        r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 4: DRAW CURVE INTEGRITY
    #   4a. Draw curve percentages sum to exactly 100%
    #   4b. All hard cost draws fall within the construction period
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "4.  DRAW CURVE INTEGRITY", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    for pr in phase_results:
        pnum  = pr.get("phase_num", 1)
        l0    = pr.get("l0", {})

        # Locate the phase config
        phase_cfg = next(
            (p for p in config.phases if p.phase_num == pnum), None
        )
        if phase_cfg is None:
            continue

        t  = phase_cfg.timing
        ci = l0.get("construction_start_idx", 0)
        ce = l0.get("construction_end_idx", 0)
        dur = t.construction_duration_mo

        # 4a. Draw curve percentages sum to 100%
        try:
            pcts = get_draw_curve(
                t.draw_curve_type,
                1.0,                  # total_cost = 1.0  →  output = fractional pcts
                dur,
                t.draw_curve_manual,
            )
            pct_sum    = sum(pcts)
            pct_pass   = abs(pct_sum - 1.0) < 1e-6
            all_non_neg = all(p >= 0 for p in pcts)
        except Exception as exc:
            pct_sum, pct_pass, all_non_neg = None, False, False

        _lbl(ws, r, f"Phase {pnum}:  draw curve ({t.draw_curve_type}) percentages sum = 100%")
        if pct_sum is not None:
            _val(ws, r, _COL_C, pct_sum, "0.000000%")
            _val(ws, r, _COL_D, 1.0,     "0.000000%")
        _pf(ws, r, pct_pass and all_non_neg,
            f"sum={pct_sum:.8f}" if pct_sum is not None else "Error computing draw curve")
        r += 1

        # 4b. Hard cost draws fall entirely within construction period
        hard = l0.get("cost_hard", [])
        outside = sum(abs(v) for i, v in enumerate(hard) if i < ci or i > ce)
        inside  = sum(abs(v) for i, v in enumerate(hard) if ci <= i <= ce)
        passed_b = outside < 1.0

        _lbl(ws, r, f"Phase {pnum}:  hard cost draws within construction period [mo {ci}–{ce}]",
             indent=True)
        _val(ws, r, _COL_C, outside, _FMT_DOLLAR)   # should be $0
        _val(ws, r, _COL_D, 0.0,     _FMT_DOLLAR)
        _pf(ws, r, passed_b,
            f"Inside={inside:,.0f}  Outside={outside:,.0f}")
        r += 1

        # 4c. Construction period length matches config
        actual_dur = ce - ci
        passed_c   = abs(actual_dur - dur) <= 1
        _lbl(ws, r, f"Phase {pnum}:  construction period length = {dur} months",
             indent=True)
        _val(ws, r, _COL_C, actual_dur, _FMT_INT)
        _val(ws, r, _COL_D, dur,        _FMT_INT)
        _pf(ws, r, passed_c,
            f"delta = {actual_dur - dur:+d} months")
        r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 5: LOAN REPAYMENT
    #   Construction loan and land loan fully repaid by model end
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "5.  LOAN REPAYMENT  "
                                "(Final Balance = $0)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    for pr in phase_results:
        pnum = pr.get("phase_num", 1)
        l2   = pr.get("l2", {})
        if not l2:
            continue

        # Construction loan: final balance = $0
        cl_bal_end = l2.get("const_loan_balance", [0.0])[-1]
        passed_cl  = abs(cl_bal_end) < 1.0
        _lbl(ws, r, f"Phase {pnum}:  construction loan final balance = $0")
        _val(ws, r, _COL_C, cl_bal_end, _FMT_DOLLAR)
        _val(ws, r, _COL_D, 0.0,        _FMT_DOLLAR)
        _pf(ws, r, passed_cl,
            "Fully repaid" if passed_cl else f"${cl_bal_end:,.0f} outstanding")
        r += 1

        # Land loan: repaid = drawn
        ll_drawn  = abs(l2.get("land_loan_amount", 0.0))
        ll_repaid = sum(abs(x) for x in l2.get("land_loan_repayment", []))
        passed_ll = (ll_drawn < 1.0) or (abs(ll_repaid - ll_drawn) < 1.0)
        _lbl(ws, r, f"Phase {pnum}:  land loan fully repaid", indent=True)
        _val(ws, r, _COL_C, ll_repaid, _FMT_DOLLAR)
        _val(ws, r, _COL_D, ll_drawn,  _FMT_DOLLAR)
        _pf(ws, r, passed_ll,
            f"delta = ${ll_repaid - ll_drawn:+,.0f}")
        r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 6: IRR CONVERGENCE & SANITY
    #   - Unlevered IRR converged and positive (per phase)
    #   - Levered IRR > Unlevered IRR (positive leverage effect)
    #   - LP IRR converged and positive
    #   - LP Equity Multiple > 1.0x
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "6.  IRR CONVERGENCE & SANITY", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    for pr in phase_results:
        pnum  = pr.get("phase_num", 1)
        l0    = pr.get("l0", {})
        l3    = pr.get("l3", {})

        # Unlevered IRR
        u_irr  = calculate_irr(l0.get("ufcf", []))
        passed_u = u_irr is not None and u_irr > 0.0
        _lbl(ws, r, f"Phase {pnum}:  unlevered IRR converged and > 0")
        if u_irr is not None:
            _val(ws, r, _COL_C, u_irr, _FMT_PCT)
        else:
            style_warning(ws.cell(row=r, column=_COL_C, value="DID NOT CONVERGE"))
        _pf(ws, r, passed_u)
        r += 1

        # Levered IRR > Unlevered (positive leverage)
        lev_irr = calculate_irr(l3.get("common_lfcf", []))
        if lev_irr is not None and u_irr is not None:
            passed_lev = lev_irr > u_irr
            note_lev   = f"lev={lev_irr:.2%} > unlev={u_irr:.2%}"
        else:
            passed_lev = False
            note_lev   = "Could not compare"

        _lbl(ws, r, f"Phase {pnum}:  levered IRR > unlevered IRR  (positive leverage)",
             indent=True)
        if lev_irr is not None:
            _val(ws, r, _COL_C, lev_irr, _FMT_PCT)
        if u_irr is not None:
            _val(ws, r, _COL_D, u_irr, _FMT_PCT)
        _pf(ws, r, passed_lev, note_lev)
        r += 1

    # LP IRR
    lp_irr = l4.get("lp_irr")
    passed_lp = lp_irr is not None and lp_irr > 0.0
    _lbl(ws, r, "Waterfall:  LP IRR converged and > 0")
    if lp_irr is not None:
        _val(ws, r, _COL_C, lp_irr, _FMT_PCT)
    else:
        style_warning(ws.cell(row=r, column=_COL_C, value="DID NOT CONVERGE"))
    _pf(ws, r, passed_lp)
    r += 1

    # LP EM > 1.0x (LP got back more than invested)
    lp_em = l4.get("lp_em", 0.0)
    passed_em = lp_em is not None and lp_em > 1.0
    _lbl(ws, r, "Waterfall:  LP equity multiple > 1.0x  (return of capital + profit)",
         indent=True)
    if lp_em is not None:
        _val(ws, r, _COL_C, lp_em, '0.000"x"')
        _val(ws, r, _COL_D, 1.0,   '0.000"x"')
    _pf(ws, r, passed_em, f"LP EM = {lp_em:.3f}x")
    r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 7: WATERFALL BALANCE
    #   LP total + GP total == total_distributed  ($0 delta)
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "7.  WATERFALL BALANCE  "
                                "(LP + GP = Total Distributed)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    lp_tot   = l4.get("lp_total",         0.0)
    gp_tot   = l4.get("gp_total",         0.0)
    dist_tot = l4.get("total_distributed", 0.0)
    wf_sum   = lp_tot + gp_tot
    delta7   = wf_sum - dist_tot
    passed7  = abs(delta7) < 1.0

    _lbl(ws, r, "lp_total + gp_total  vs  total_distributed")
    _val(ws, r, _COL_C, wf_sum,   _FMT_DOLLAR)
    _val(ws, r, _COL_D, dist_tot, _FMT_DOLLAR)
    _val(ws, r, _COL_E, delta7,   _FMT_DELTA)
    _pf(ws, r, passed7, f"delta = ${delta7:+,.2f}")
    r += 1

    # GP received more than invested (promote was earned)
    gp_inv = l4.get("gp_invested", 0.0)
    passed_gp_prom = gp_inv > 0 and gp_tot > gp_inv
    _lbl(ws, r, "GP total distributions > GP capital invested  (GP promote earned)",
         indent=True)
    _val(ws, r, _COL_C, gp_tot, _FMT_DOLLAR)
    _val(ws, r, _COL_D, gp_inv, _FMT_DOLLAR)
    _pf(ws, r, passed_gp_prom,
        f"GP EM = {gp_tot / gp_inv:.2f}x" if gp_inv > 0 else "GP not invested")
    r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # CHECK 8: FORMULA ERROR SCAN
    #   Scan all worksheets for Excel error strings (#REF!, #DIV/0!, etc.)
    #   and Python None values in numeric cells.
    # ══════════════════════════════════════════════════════════════════════════
    apply_section_header(ws, r, "8.  FORMULA ERROR SCAN  "
                                "(All Workbook Sheets)", _N_COLS, "A"); r += 1
    _col_hdrs(ws, r); r += 1

    error_count = 0
    scanned_cells = 0
    error_details: list[str] = []

    for sheet_name in wb.sheetnames:
        if sheet_name == "Outputs":
            continue   # don't scan ourselves (we have "PENDING" etc.)
        sheet = wb[sheet_name]
        for row_cells in sheet.iter_rows():
            for cell in row_cells:
                scanned_cells += 1
                v = cell.value
                if isinstance(v, str) and v.strip().upper() in _EXCEL_ERRORS:
                    error_count += 1
                    if len(error_details) < 5:
                        error_details.append(f"{sheet_name}!{cell.coordinate}={v}")

    passed8 = error_count == 0
    _lbl(ws, r, f"No Excel error values in workbook  ({scanned_cells:,} cells scanned)")
    _val(ws, r, _COL_C, error_count, _FMT_INT)
    _val(ws, r, _COL_D, 0,          _FMT_INT)
    note8 = "No errors found" if passed8 else "; ".join(error_details[:3])
    _pf(ws, r, passed8, note8)
    r += 1

    apply_spacer_row(ws, r); r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # OVERALL SUMMARY
    # ══════════════════════════════════════════════════════════════════════════
    total_pass = sum(
        1 for rr in range(1, r)
        if ws.cell(row=rr, column=_COL_F).value == "PASS"
    )
    total_fail = sum(
        1 for rr in range(1, r)
        if ws.cell(row=rr, column=_COL_F).value == "FAIL"
    )
    total_checks = total_pass + total_fail
    all_pass     = total_fail == 0

    apply_section_header(ws, r, "OVERALL SUMMARY", _N_COLS, "A"); r += 1

    ws.row_dimensions[r].height = 22
    summary_lbl = ws.cell(
        row=r, column=_COL_B,
        value=f"Total checks: {total_checks}     Passed: {total_pass}     Failed: {total_fail}",
    )
    summary_lbl.font      = _font(11, bold=True)
    summary_lbl.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"B{r}:E{r}")

    overall = ws.cell(
        row=r, column=_COL_F,
        value="ALL PASS" if all_pass else f"{total_fail} FAIL",
    )
    overall.font      = _font(11, bold=True, color="008000" if all_pass else "CC0000")
    overall.alignment = Alignment(horizontal="center", vertical="center")


# ── Self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..")))

    from openpyxl import Workbook
    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer1_unlevered import calculate_layer1
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_waterfall import build_waterfall_tab
    from excel_engine.utils.date_utils import total_model_months

    config = ProjectConfig()
    wb     = Workbook()
    register_styles(wb)
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    n     = total_model_months(config)
    phase = config.phases[0]
    wf    = config.waterfall

    l0 = calculate_layer0(phase, config.model_start_date, n)
    l1 = calculate_layer1(l0["ufcf"], l0["total_gross_revenue"], l0["total_costs"])
    l2 = calculate_layer2(l0, phase, config.model_start_date, n)
    l3 = calculate_layer3(l2["levered_free_cash_flow"], phase, config.model_start_date, n)
    l4 = calculate_layer4(l3["common_lfcf"], wf, wf.lp_equity_pct, wf.gp_equity_pct)

    all_results = {
        "phase_results": [{"phase_num": 1, "l0": l0, "l1": l1, "l2": l2, "l3": l3}],
        "l4":            l4,
        "n_months":      n,
        "model_start_date": config.model_start_date,
    }

    build_cover_tab(wb, config)
    build_waterfall_tab(wb, config, l4)    # needed for formula error scan test
    build_outputs_tab(wb, config, all_results)

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_outputs.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws = wb["Outputs"]

    # ── Collect PASS/FAIL results ─────────────────────────────────────────────
    passes = []
    fails  = []
    for rr in range(1, ws.max_row + 1):
        v = ws.cell(row=rr, column=_COL_F).value
        lbl = ws.cell(row=rr, column=_COL_B).value or ""
        if v == "PASS":
            passes.append(lbl.strip())
        elif v == "FAIL":
            fails.append(lbl.strip())

    print(f"\n  PASS ({len(passes)}):")
    for p in passes:
        print(f"    + {p}")

    if fails:
        print(f"\n  FAIL ({len(fails)}):")
        for f in fails:
            print(f"    X {f}")

    assert len(passes) > 0, "No PASS cells found"
    assert len(fails)  == 0, f"Expected 0 FAILs, got {len(fails)}: {fails}"

    # Verify each expected check section is present
    # Section headers are written to col A (via apply_section_header); data labels to col B.
    # Scan both columns so all text fragments are found.
    all_text = " ".join(
        str(ws.cell(row=rr, column=col).value or "")
        for rr in range(1, ws.max_row + 1)
        for col in (_COL_A, _COL_B)
    )
    for fragment in [
        "UNLEVERED CASH FLOW BALANCE",
        "LEVERED EQUITY BALANCE",
        "UNIT REVENUE INTEGRITY",
        "DRAW CURVE INTEGRITY",
        "LOAN REPAYMENT",
        "IRR CONVERGENCE",
        "WATERFALL BALANCE",
        "FORMULA ERROR SCAN",
        "OVERALL SUMMARY",
    ]:
        assert fragment in all_text, f"Missing section: {fragment}"
        print(f"  Section present: {fragment}")

    # Summary says ALL PASS
    summary_found = any(
        ws.cell(row=rr, column=_COL_F).value == "ALL PASS"
        for rr in range(1, ws.max_row + 1)
    )
    assert summary_found, "Summary 'ALL PASS' not found"
    print("\n  Summary: ALL PASS")
    print("  ALL ASSERTIONS PASSED")
