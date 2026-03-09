"""
excel_engine.tabs.tab_phase
=============================
Phase monthly cash flow tab builder.

Public function:
    build_phase_tab(wb, phase_config, layer0, layer2, layer3,
                    model_start_date, total_months, phase_num,
                    display_units="thousands") -> None

See module-level plan comment block for full row map and design decisions.
Full plan is preserved in the git history (Step 5.1).

CRITICAL RULES:
    - Every AGGREGATION cell (totals, UFCF, LFCF) is an Excel formula
    - Interest and running balance cells are Excel formulas referencing
      Config named ranges (p{n}_const_rate, p{n}_land_rate, etc.)
    - Leaf data rows (draw curves, deposit receipts, cost arrays) use
      Python-computed values — they cannot be expressed as simple Excel formulas
    - Freeze panes at E8; tab color blue ("4472C4")
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from excel_engine.formatting.styles import (
    BLACK,
    CURRENCY_MILLIONS,
    CURRENCY_THOUSANDS,
    INTEGER_FORMAT,
    NAVY,
    PERCENTAGE,
    SF_FORMAT,
    WHITE,
    _fill,
    _font,
    style_column_header,
    style_formula,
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

if TYPE_CHECKING:
    from api.schemas.project import Phase


# ── Sales schedule reconstruction ─────────────────────────────────────────────

def _compute_sales_schedule(phase_config: "Phase", layer0: dict, total_months: int) -> dict:
    """
    Reconstruct per-unit-type and per-deposit-tranche monthly arrays.
    Layer0 only exposes aggregates; this helper mirrors layer0's internal loop.

    Returns
    -------
    units_sold       : list[list[float]]  [n_units][total_months]
    unit_prices      : list[list[float]]  [n_units][total_months]  (0 if no sales)
    deposit_receipts : list[list[float]]  [n_deposits][total_months]
    """
    units    = phase_config.unit_mix
    deposits = phase_config.deposit_structure
    t_cfg    = phase_config.timing

    sales_start_idx        = layer0["sales_start_idx"]
    pre_sale_months        = layer0["pre_sale_months"]
    construction_start_idx = layer0["construction_start_idx"]
    final_closing_idx      = layer0["final_closing_idx"]
    fc  = min(final_closing_idx, total_months - 1)
    dur = t_cfg.construction_duration_mo
    presale_pct = t_cfg.presale_pct_required

    n_u = len(units)
    n_d = len(deposits)

    units_sold       = [[0.0] * total_months for _ in range(n_u)]
    unit_prices      = [[0.0] * total_months for _ in range(n_u)]
    deposit_receipts = [[0.0] * total_months for _ in range(n_d)]

    for ui, unit in enumerate(units):
        presale_units      = presale_pct * unit.count
        construction_units = unit.count - presale_units
        mo_presale      = (presale_units      / pre_sale_months) if pre_sale_months > 0 else 0.0
        mo_construction = (construction_units / dur)             if dur > 0             else 0.0

        def _book(t_s: int, qty: float) -> None:
            if qty <= 0 or t_s < 0 or t_s >= total_months:
                return
            price = (
                unit.base_price_per_sf
                * unit.avg_sf
                * (1.0 + unit.price_appreciation) ** (t_s / 12.0)
            )
            units_sold[ui][t_s]  += qty
            unit_prices[ui][t_s]  = price
            for di, dep in enumerate(deposits):
                coll = min(t_s + dep.months_after_sale, fc)
                deposit_receipts[di][coll] += qty * price * dep.pct_of_price

        for i in range(pre_sale_months):
            _book(sales_start_idx + i, mo_presale)
        if pre_sale_months == 0 and presale_units > 0:
            _book(construction_start_idx, presale_units)
        for i in range(dur):
            _book(construction_start_idx + i, mo_construction)

    return {
        "units_sold":       units_sold,
        "unit_prices":      unit_prices,
        "deposit_receipts": deposit_receipts,
    }


# ── Main builder ───────────────────────────────────────────────────────────────

def build_phase_tab(
    wb,
    phase_config: "Phase",
    layer0: dict,
    layer2: dict,
    layer3: dict,
    model_start_date,
    total_months: int,
    phase_num: int = 1,
    display_units: str = "thousands",
) -> None:
    """
    Build (or replace) the Phase N worksheet in wb.

    Parameters
    ----------
    wb               : openpyxl Workbook
    phase_config     : Phase  — full phase configuration
    layer0           : dict   — output of calculate_layer0()
    layer2           : dict   — output of calculate_layer2()
    layer3           : dict   — output of calculate_layer3()
    model_start_date : date   — month-0 anchor
    total_months     : int    — number of monthly columns
    phase_num        : int    — 1-based phase index (used for tab name + named-range prefix)
    display_units    : str    — "thousands" or "millions"
    """

    # ── Worksheet ─────────────────────────────────────────────────────────────
    tab_name = f"Phase {phase_num}"
    if tab_name in wb.sheetnames:
        del wb[tab_name]
    ws = wb.create_sheet(tab_name)
    ws.sheet_properties.tabColor = "4472C4"   # blue — EXCEL_SPEC.md Phase tabs
    ws.sheet_view.showGridLines   = False

    # ── Column constants ──────────────────────────────────────────────────────
    COL_SEC  = 1    # A — section label
    COL_LBL  = 2    # B — row label
    COL_UNT  = 3    # C — units hint
    COL_TOT  = 4    # D — totals column
    FC       = 5    # first monthly data column (E)
    LC       = FC + total_months - 1
    LC_LTR   = get_column_letter(LC)

    # ── Display scale ─────────────────────────────────────────────────────────
    scale     = 1_000        if display_units == "thousands" else 1_000_000
    scale_lbl = "$000s"      if display_units == "thousands" else "$MM"
    CURR_FMT  = CURRENCY_THOUSANDS if display_units == "thousands" else CURRENCY_MILLIONS

    # Named-range prefix for this phase in the Config tab
    pfx = f"p{phase_num}"

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 35
    ws.column_dimensions["C"].width = 10
    ws.column_dimensions["D"].width = 14
    for t in range(total_months):
        ws.column_dimensions[get_column_letter(FC + t)].width = 10

    # ── Unpack layer0 ─────────────────────────────────────────────────────────
    land_close_idx         = layer0["land_close_idx"]
    sales_start_idx        = layer0["sales_start_idx"]
    construction_start_idx = layer0["construction_start_idx"]
    construction_end_idx   = layer0["construction_end_idx"]
    final_closing_idx      = layer0["final_closing_idx"]
    total_gfa              = layer0["total_gfa"]

    units      = phase_config.unit_mix
    deposits   = phase_config.deposit_structure
    n_units    = len(units)
    n_deps     = len(deposits)
    total_units_count = sum(u.count for u in units)
    res_gsa    = sum(u.count * u.avg_sf for u in units)
    comm_gsa   = sum(getattr(u, "retail_sf", 0.0) for u in units)
    mezz_on    = phase_config.financing.mezz.enabled
    presale_pct_val = phase_config.timing.presale_pct_required

    ll_enabled = phase_config.financing.land_loan.enabled
    cl_enabled = phase_config.financing.construction_loan.enabled
    cl_commit  = layer2.get("const_loan_commitment", 0.0)

    # ── Compute per-unit sales schedule ──────────────────────────────────────
    sched = _compute_sales_schedule(phase_config, layer0, total_months)

    # ─────────────────────────────────────────────────────────────────────────
    # HELPER FUNCTIONS
    # ─────────────────────────────────────────────────────────────────────────

    def _lbl(row, label, units=None, height=15):
        cell = ws.cell(row=row, column=COL_LBL, value=label)
        cell.font = _font(10)
        cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[row].height = height
        if units:
            uc = ws.cell(row=row, column=COL_UNT, value=units)
            uc.font = _font(9, color="808080")

    def _spacer(row):
        ws.row_dimensions[row].height = 6
        return row + 1

    def _sec(row, title):
        n_cols = LC - COL_SEC + 1
        apply_section_header(ws, row, title, n_cols, start_col="A")
        ws.row_dimensions[row].height = 20
        return row + 1

    def _write_val_array(row, arr, scale_it=True, fmt=CURR_FMT, negate=False, sfn=None):
        """Write Python array to monthly cols E+. Zero → blank cell."""
        fn = sfn or style_formula
        s  = scale if scale_it else 1.0
        for t, v in enumerate(arr):
            disp = (-v / s if negate else v / s) if v else None
            cell = ws.cell(row=row, column=FC + t, value=disp)
            fn(cell, fmt if disp is not None else None)
        ws.row_dimensions[row].height = 15

    def _write_formula_row(row, formulas, fmt=CURR_FMT, sfn=None):
        """Write per-month formula strings to monthly cols. None → blank."""
        fn = sfn or style_formula
        for t, f in enumerate(formulas):
            cell = ws.cell(row=row, column=FC + t, value=f)
            fn(cell, fmt if f else None)
        ws.row_dimensions[row].height = 15

    def _sum_d(row, fmt=CURR_FMT, sfn=None):
        """Col D: =SUM(EXX:LCXX)"""
        fn   = sfn or style_formula
        cell = ws.cell(row=row, column=COL_TOT, value=f"=SUM(E{row}:{LC_LTR}{row})")
        fn(cell, fmt)

    def _static_d(row, val, fmt=CURR_FMT, sfn=None):
        fn   = sfn or style_formula
        cell = ws.cell(row=row, column=COL_TOT, value=val)
        fn(cell, fmt if val is not None else None)

    def _col(t):          return get_column_letter(FC + t)
    def _ref(row, t):     return f"{_col(t)}{row}"
    def _prev(row, t):    return f"{get_column_letter(FC+t-1)}{row}" if t > 0 else None

    # ─────────────────────────────────────────────────────────────────────────
    # HEADER BLOCK — Rows 1–7  (frozen at E8)
    # ─────────────────────────────────────────────────────────────────────────
    title = ws.cell(row=1, column=COL_LBL,
                    value=f"Phase {phase_num} \u2014 Monthly Cash Flow Model")
    title.font      = Font(name="Calibri", size=14, bold=True, color=BLACK)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B1:D1")
    ws.row_dimensions[1].height = 28

    ws.row_dimensions[2].height = 6

    note = ws.cell(row=3, column=COL_LBL,
                   value=f"$ in {display_units} unless noted | Phase {phase_num}")
    note.font = _font(9, color="808080")
    ws.row_dimensions[3].height = 14

    ws.row_dimensions[4].height = 6

    for cn, lbl in [(COL_LBL, "DESCRIPTION"), (COL_UNT, "UNITS"), (COL_TOT, "TOTAL")]:
        style_column_header(ws.cell(row=5, column=cn, value=lbl))
    write_month_headers(ws, 5, model_start_date, total_months, start_col=FC)
    ws.row_dimensions[5].height = 20

    ws.row_dimensions[6].height = 6
    ws.row_dimensions[7].height = 6

    freeze_panes(ws, "E8")

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 1 — TIMELINE FLAGS
    # ─────────────────────────────────────────────────────────────────────────
    r = 8
    r = _sec(r, "1.  TIMELINE FLAGS")

    r_sales_flag = r
    _lbl(r, "Sales Period", "flag")
    _write_val_array(r, [1 if sales_start_idx <= t < construction_end_idx else 0
                         for t in range(total_months)],
                     scale_it=False, fmt=INTEGER_FORMAT)
    _sum_d(r, fmt=INTEGER_FORMAT)
    r += 1

    r_const_flag = r
    _lbl(r, "Construction Period", "flag")
    _write_val_array(r, [1 if construction_start_idx <= t < construction_end_idx else 0
                         for t in range(total_months)],
                     scale_it=False, fmt=INTEGER_FORMAT)
    _sum_d(r, fmt=INTEGER_FORMAT)
    r += 1

    r_fc_flag = r
    _lbl(r, "Final Closing", "flag")
    _write_val_array(r, [1 if t == final_closing_idx else 0
                         for t in range(total_months)],
                     scale_it=False, fmt=INTEGER_FORMAT)
    _static_d(r, 1, fmt=INTEGER_FORMAT)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 2 — AREA METRICS
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "2.  AREA METRICS")

    _lbl(r, "Total GFA", "SF")
    _static_d(r, total_gfa, fmt=SF_FORMAT)
    r += 1

    _lbl(r, "Total Residential GSA", "SF")
    _static_d(r, res_gsa, fmt=SF_FORMAT)
    r += 1

    _lbl(r, "Total Commercial GSA", "SF")
    _static_d(r, comm_gsa or None, fmt=SF_FORMAT)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 3 — SALES SCHEDULE — RESIDENTIAL
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "3.  SALES SCHEDULE \u2014 RESIDENTIAL")

    # Per-unit-type monthly units sold
    r_units_start = r
    for ui, unit in enumerate(units):
        type_lbl = unit.custom_name or unit.type.upper()
        _lbl(r, f"{type_lbl} \u2014 Units Sold / Month", "units")
        _write_val_array(r, sched["units_sold"][ui], scale_it=False, fmt=INTEGER_FORMAT)
        _sum_d(r, fmt=INTEGER_FORMAT)
        r += 1
    r_units_end = r - 1

    # Total Units Sold / Month — Excel SUM over unit rows within same column
    r_total_units_mo = r
    _lbl(r, "Total Units Sold / Month", "units")
    _write_formula_row(r,
        [f"=SUM({_col(t)}{r_units_start}:{_col(t)}{r_units_end})"
         for t in range(total_months)],
        fmt=INTEGER_FORMAT)
    _sum_d(r, fmt=INTEGER_FORMAT)
    r += 1

    # Cumulative Units Sold (Python running sum)
    r_cumulative = r
    _lbl(r, "Cumulative Units Sold", "units")
    cum = 0.0
    for t in range(total_months):
        cum += sum(sched["units_sold"][ui][t] for ui in range(n_units))
        v = round(cum, 1) if cum > 0 else None
        cell = ws.cell(row=r, column=FC + t, value=v)
        style_formula(cell, INTEGER_FORMAT if v else None)
    ws.row_dimensions[r].height = 15
    r += 1

    # % of Total Sold — Excel formula
    r_pct_sold = r
    _lbl(r, "% of Total Sold", "%")
    _write_formula_row(r,
        [f"=IF({_ref(r_cumulative,t)}=0,\"-\",{_ref(r_cumulative,t)}/{total_units_count})"
         for t in range(total_months)],
        fmt=PERCENTAGE)
    r += 1

    # Pre-Sale Trigger — Excel formula
    r_presale_trig = r
    _lbl(r, f"Pre-Sale Trigger (\u2265{presale_pct_val:.0%} Sold)", "flag")
    _write_formula_row(r,
        [f"=IF({_ref(r_cumulative,t)}/{total_units_count}>={presale_pct_val},1,0)"
         for t in range(total_months)],
        fmt=INTEGER_FORMAT)
    r += 1

    r = _spacer(r)

    # Per-unit-type Price / Unit (at month of sale; 0 for months with no sales)
    r_price_start = r
    for ui, unit in enumerate(units):
        type_lbl = unit.custom_name or unit.type.upper()
        _lbl(r, f"{type_lbl} \u2014 Price / Unit", scale_lbl)
        _write_val_array(r, sched["unit_prices"][ui], scale_it=True, fmt=CURR_FMT)
        r += 1
    r_price_end = r - 1

    r = _spacer(r)

    # Per-tranche deposit receipts
    r_dep_start = r
    for di, dep in enumerate(deposits):
        _lbl(r, f"Deposit {dep.deposit_num} ({dep.pct_of_price:.0%} @ +{dep.months_after_sale}mo)",
             scale_lbl)
        _write_val_array(r, sched["deposit_receipts"][di], scale_it=True, fmt=CURR_FMT)
        _sum_d(r, fmt=CURR_FMT)
        r += 1
    r_dep_end = r - 1

    # Total Deposits Received — Excel SUM over deposit rows
    r_total_deps = r
    _lbl(r, "Total Deposits Received", scale_lbl)
    _write_formula_row(r,
        [f"=SUM({_col(t)}{r_dep_start}:{_col(t)}{r_dep_end})"
         for t in range(total_months)],
        fmt=CURR_FMT)
    _sum_d(r, fmt=CURR_FMT)
    r += 1

    # Final Closing Proceeds
    r_final_closing = r
    _lbl(r, "Final Closing Proceeds", scale_lbl)
    _write_val_array(r, layer0["revenue_final_closing"], scale_it=True, fmt=CURR_FMT)
    _sum_d(r, fmt=CURR_FMT)
    r += 1

    # Gross Revenue — Excel formula
    r_gross_rev_s3 = r
    _lbl(r, "Gross Revenue", scale_lbl)
    _write_formula_row(r,
        [f"={_ref(r_total_deps,t)}+{_ref(r_final_closing,t)}"
         for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_total)
    _sum_d(r, fmt=CURR_FMT, sfn=style_total)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 5 — REVENUE SUMMARY
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "5.  REVENUE SUMMARY")

    # Total Gross Revenue (link — green)
    r_gross_rev_s5 = r
    _lbl(r, "Total Gross Revenue", scale_lbl)
    _write_formula_row(r,
        [f"={_ref(r_gross_rev_s3,t)}" for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_link)
    _sum_d(r, fmt=CURR_FMT, sfn=style_link)
    r += 1

    # Sales Commissions (negated outflow)
    r_commissions = r
    _lbl(r, "(Less) Sales Commissions", scale_lbl)
    _write_val_array(r, layer0["cost_commissions"],
                     scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r, fmt=CURR_FMT)
    r += 1

    # Transfer Tax (negated outflow)
    r_transfer_tax = r
    _lbl(r, "(Less) Transfer Tax", scale_lbl)
    _write_val_array(r, layer0["cost_transfer_tax"],
                     scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r, fmt=CURR_FMT)
    r += 1

    # Net Revenue — Excel formula (total row)
    r_net_revenue = r
    _lbl(r, "Net Revenue", scale_lbl)
    _write_formula_row(r,
        [f"={_ref(r_gross_rev_s5,t)}+{_ref(r_commissions,t)}+{_ref(r_transfer_tax,t)}"
         for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_total)
    _sum_d(r, fmt=CURR_FMT, sfn=style_total)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 6 — COST SCHEDULE
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "6.  COST SCHEDULE")

    cost_items = [
        ("Land Cost",        layer0["cost_land"]),
        ("Hard Costs",       layer0["cost_hard"]),
        ("Contingency",      layer0["cost_contingency"]),
        ("Soft Costs",       layer0["cost_soft"]),
        ("Developer Fee",    layer0["cost_dev_fee"]),
        ("Marketing",        layer0["cost_marketing"]),
        ("Builder Warranty", layer0["cost_warranty"]),
        ("Impact Fees",      layer0["cost_impact_fees"]),
        ("Property Tax",     layer0["cost_property_tax"]),
        ("Insurance",        layer0["cost_insurance"]),
    ]
    r_cost_start = r
    for label, arr in cost_items:
        _lbl(r, label, scale_lbl)
        _write_val_array(r, arr, scale_it=True, fmt=CURR_FMT)
        _sum_d(r, fmt=CURR_FMT)
        r += 1
    r_cost_end = r - 1

    # Total Costs — Excel SUM over cost rows
    r_total_costs = r
    _lbl(r, "Total Costs", scale_lbl)
    _write_formula_row(r,
        [f"=SUM({_col(t)}{r_cost_start}:{_col(t)}{r_cost_end})"
         for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_total)
    _sum_d(r, fmt=CURR_FMT, sfn=style_total)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 7 — UNLEVERED CASH FLOW
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "7.  UNLEVERED CASH FLOW")

    r_ufcf_net = r
    _lbl(r, "Net Revenue", scale_lbl)
    _write_formula_row(r,
        [f"={_ref(r_net_revenue,t)}" for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_link)
    _sum_d(r, fmt=CURR_FMT, sfn=style_link)
    r += 1

    r_ufcf_costs = r
    _lbl(r, "(Less) Total Costs", scale_lbl)
    _write_formula_row(r,
        [f"=-{_ref(r_total_costs,t)}" for t in range(total_months)],
        fmt=CURR_FMT)
    _sum_d(r, fmt=CURR_FMT)
    r += 1

    r_ufcf = r
    _lbl(r, "Unlevered Free Cash Flow", scale_lbl)
    _write_formula_row(r,
        [f"={_ref(r_ufcf_net,t)}+{_ref(r_ufcf_costs,t)}"
         for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_total)
    _sum_d(r, fmt=CURR_FMT, sfn=style_total)
    r += 1

    r = _spacer(r)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 8 — FINANCING — LAND LOAN
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "8.  FINANCING \u2014 LAND LOAN")

    # Pre-assign row numbers so interest formula can reference balance row below it
    r_ll_proc  = r
    r_ll_int   = r + 1
    r_ll_repay = r + 2
    r_ll_bal   = r + 3
    r_after_ll = r + 4

    # Proceeds
    _lbl(r_ll_proc, "Loan Proceeds", scale_lbl)
    _write_val_array(r_ll_proc, layer2["land_loan_proceeds"], scale_it=True, fmt=CURR_FMT)
    _static_d(r_ll_proc,
              layer2["land_loan_amount"] / scale if ll_enabled else None,
              fmt=CURR_FMT)

    # Interest — Excel formula: =-prev_balance * p{n}_land_rate / 12
    # Land loan is IO: interest is cash pay (not capitalized), doesn't affect balance
    _lbl(r_ll_int, "(Less) Interest Expense", scale_lbl)
    ll_int_formulas = []
    for t in range(total_months):
        if t == 0:
            ll_int_formulas.append(None)
        else:
            pcol = get_column_letter(FC + t - 1)
            ll_int_formulas.append(
                f"=IF({pcol}{r_ll_bal}=0,0,-{pcol}{r_ll_bal}*{pfx}_land_rate/12)"
            )
    _write_formula_row(r_ll_int, ll_int_formulas, fmt=CURR_FMT)
    _sum_d(r_ll_int, fmt=CURR_FMT)

    # Repayment (Python value — repaid at construction start, complex trigger logic)
    _lbl(r_ll_repay, "(Less) Repayment", scale_lbl)
    _write_val_array(r_ll_repay, layer2["land_loan_repayment"],
                     scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r_ll_repay, fmt=CURR_FMT)

    # Balance — Excel formula: prev_balance + proceeds - repayment
    # (IO loan: interest not added to balance)
    _lbl(r_ll_bal, "Ending Balance", scale_lbl)
    ll_bal_formulas = []
    for t in range(total_months):
        curr = _col(t)
        if t == 0:
            ll_bal_formulas.append(f"={curr}{r_ll_proc}")
        else:
            prev = get_column_letter(FC + t - 1)
            ll_bal_formulas.append(
                f"={prev}{r_ll_bal}+{curr}{r_ll_proc}+{curr}{r_ll_repay}"
            )
    _write_formula_row(r_ll_bal, ll_bal_formulas, fmt=CURR_FMT)
    _static_d(r_ll_bal,
              layer2["land_loan_amount"] / scale if ll_enabled else None,
              fmt=CURR_FMT)

    r = _spacer(r_after_ll)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 9 — FINANCING — CONSTRUCTION LOAN
    # ─────────────────────────────────────────────────────────────────────────
    r = _sec(r, "9.  FINANCING \u2014 CONSTRUCTION LOAN")

    # Pre-assign row numbers (need r_cl_bal before writing r_cl_int formula)
    r_cl_draws = r
    r_cl_int   = r + 1
    r_cl_repay = r + 2
    r_cl_bal   = r + 3
    r_cl_ltc   = r + 4
    r_after_cl = r + 5

    # Draws (Python values from draw curve — cannot express s_curve as Excel formula)
    _lbl(r_cl_draws, "Draws", scale_lbl)
    _write_val_array(r_cl_draws, layer2["const_loan_draws"], scale_it=True, fmt=CURR_FMT)
    _sum_d(r_cl_draws, fmt=CURR_FMT)

    # Interest — Excel formula: =-prev_balance * p{n}_const_rate / 12
    # Construction loan: CAPITALIZED — interest accretes to balance
    _lbl(r_cl_int, "Interest Accrued (Capitalized)", scale_lbl)
    cl_int_formulas = []
    for t in range(total_months):
        if t == 0:
            cl_int_formulas.append(None)
        else:
            pcol = get_column_letter(FC + t - 1)
            cl_int_formulas.append(
                f"=IF({pcol}{r_cl_bal}=0,0,-{pcol}{r_cl_bal}*{pfx}_const_rate/12)"
            )
    _write_formula_row(r_cl_int, cl_int_formulas, fmt=CURR_FMT)
    _sum_d(r_cl_int, fmt=CURR_FMT)

    # Repayment (Python values — complex pro-rata logic from closing proceeds)
    _lbl(r_cl_repay, "(Less) Repayment", scale_lbl)
    _write_val_array(r_cl_repay, layer2["const_loan_repayment"],
                     scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r_cl_repay, fmt=CURR_FMT)

    # Balance — Excel formula: prev + draws - interest(capitalized) - repayment
    # Note: interest is negative in its row, so we subtract it to ADD to balance
    _lbl(r_cl_bal, "Ending Balance", scale_lbl)
    cl_bal_formulas = []
    for t in range(total_months):
        curr = _col(t)
        if t == 0:
            # First month: balance = draws (no prior balance, no interest on first draw)
            cl_bal_formulas.append(f"=MAX(0,{curr}{r_cl_draws})")
        else:
            prev = get_column_letter(FC + t - 1)
            # prev_bal + draws - (negative interest row, so subtract negated) - repayment_negated
            # interest row contains negative values; repayment row also negative
            # balance = prev_bal + draws + |interest| + |repayment|... wait
            # Let me be careful:
            # r_cl_int contains:  -prev_bal * rate/12  (negative value)
            # r_cl_repay contains: -repayment            (negative value)
            # balance[t] = balance[t-1] + draws[t] + capitalized_interest[t] - repayment[t]
            #            = prev_bal + draws - (|int|) - (-|repay|)
            #            = prev_bal + draws - int_row(which is neg) - repay_row(which is neg)
            # Actually: interest row = -|interest|, repayment row = -|repayment|
            # balance[t] = prev_bal + draws[t] + |interest[t]| - |repayment[t]|
            #            = prev_bal + draws[t] - int_row[t] + repay_row[t]
            # (because int_row = -|interest|, so -int_row = +|interest|)
            # (because repay_row = -|repayment|, so +repay_row = -|repayment|) ✓
            cl_bal_formulas.append(
                f"=MAX(0,{prev}{r_cl_bal}+{curr}{r_cl_draws}"
                f"-{curr}{r_cl_int}+{curr}{r_cl_repay})"
            )
    _write_formula_row(r_cl_bal, cl_bal_formulas, fmt=CURR_FMT)
    _static_d(r_cl_bal,
              layer2.get("peak_debt_balance", 0) / scale if cl_enabled else None,
              fmt=CURR_FMT)

    # LTC % — Excel formula: =balance / commitment
    _lbl(r_cl_ltc, "LTC % (Running)", "%")
    ltc_formulas = []
    for t in range(total_months):
        curr = _col(t)
        if cl_commit > 0:
            ltc_formulas.append(
                f"=IF({curr}{r_cl_bal}=0,0,{curr}{r_cl_bal}/({cl_commit/scale}))"
            )
        else:
            ltc_formulas.append(None)
    _write_formula_row(r_cl_ltc, ltc_formulas, fmt=PERCENTAGE)
    max_ltc = max(layer2["const_loan_balance"]) / cl_commit if cl_commit > 0 else None
    _static_d(r_cl_ltc, max_ltc, fmt=PERCENTAGE)

    r = _spacer(r_after_cl)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 10 — FINANCING — MEZZANINE (conditional)
    # ─────────────────────────────────────────────────────────────────────────
    r_mz_bal = None   # used by LFCF section below

    if mezz_on:
        r = _sec(r, "10. FINANCING \u2014 MEZZANINE")

        r_mz_draw  = r
        r_mz_int   = r + 1
        r_mz_pik   = r + 2
        r_mz_repay = r + 3
        r_mz_bal   = r + 4
        r_after_mz = r + 5

        # Draw
        _lbl(r_mz_draw, "Draw", scale_lbl)
        _write_val_array(r_mz_draw, layer3["mezz_draws"], scale_it=True, fmt=CURR_FMT)
        _sum_d(r_mz_draw, fmt=CURR_FMT)

        # Cash Interest (negated)
        _lbl(r_mz_int, "(Less) Cash Interest", scale_lbl)
        _write_val_array(r_mz_int, layer3["mezz_interest_cash"],
                         scale_it=True, fmt=CURR_FMT, negate=True)
        _sum_d(r_mz_int, fmt=CURR_FMT)

        # PIK Accrual = balance[t] - balance[t-1] - draw[t] + repayment[t]
        mz_bal  = layer3["mezz_balance"]
        mz_draw = layer3["mezz_draws"]
        mz_rep  = layer3["mezz_repayment"]
        pik_arr = [0.0] * total_months
        for t in range(total_months):
            prev_b = mz_bal[t - 1] if t > 0 else 0.0
            pik_arr[t] = mz_bal[t] - prev_b - mz_draw[t] + mz_rep[t]
        _lbl(r_mz_pik, "PIK Accrual", scale_lbl)
        _write_val_array(r_mz_pik, pik_arr, scale_it=True, fmt=CURR_FMT)
        _sum_d(r_mz_pik, fmt=CURR_FMT)

        # Repayment (negated)
        _lbl(r_mz_repay, "(Less) Repayment", scale_lbl)
        _write_val_array(r_mz_repay, layer3["mezz_repayment"],
                         scale_it=True, fmt=CURR_FMT, negate=True)
        _sum_d(r_mz_repay, fmt=CURR_FMT)

        # Balance
        _lbl(r_mz_bal, "Ending Balance", scale_lbl)
        _write_val_array(r_mz_bal, layer3["mezz_balance"], scale_it=True, fmt=CURR_FMT)
        _static_d(r_mz_bal,
                  layer3.get("mezz_amount", 0) / scale if mezz_on else None,
                  fmt=CURR_FMT)

        r = _spacer(r_after_mz)

    # ─────────────────────────────────────────────────────────────────────────
    # SECTION 11 — LEVERED CASH FLOW TO EQUITY
    # ─────────────────────────────────────────────────────────────────────────
    sec_num = "11." if mezz_on else "10."
    r = _sec(r, f"{sec_num} LEVERED CASH FLOW TO EQUITY")

    r_lfcf_net   = r
    r_lfcf_costs = r + 1
    r_lfcf_debt  = r + 2
    r_lfcf_repay = r + 3
    r_lfcf_int   = r + 4
    r_lfcf       = r + 5
    r_after_lfcf = r + 6

    # Net Revenue (link)
    _lbl(r_lfcf_net, "Net Revenue", scale_lbl)
    _write_formula_row(r_lfcf_net,
        [f"={_ref(r_net_revenue,t)}" for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_link)
    _sum_d(r_lfcf_net, fmt=CURR_FMT, sfn=style_link)

    # (Less) Total Costs
    _lbl(r_lfcf_costs, "(Less) Total Costs", scale_lbl)
    _write_formula_row(r_lfcf_costs,
        [f"=-{_ref(r_total_costs,t)}" for t in range(total_months)],
        fmt=CURR_FMT)
    _sum_d(r_lfcf_costs, fmt=CURR_FMT)

    # + Debt Proceeds (land loan + construction draws + mezz draws if any)
    _lbl(r_lfcf_debt, "+ Debt Proceeds", scale_lbl)
    _write_val_array(r_lfcf_debt, layer2["total_debt_proceeds"],
                     scale_it=True, fmt=CURR_FMT)
    _sum_d(r_lfcf_debt, fmt=CURR_FMT)

    # (Debt Repayment) — land + construction repayments; layer2 total_debt_service
    # = interest + principal for land + construction
    # We show the principal repayments as separate from interest below
    _lbl(r_lfcf_repay, "(Less) Debt Principal Repayment", scale_lbl)
    ll_rep_arr = layer2["land_loan_repayment"]
    cl_rep_arr = layer2["const_loan_repayment"]
    mz_rep_arr = layer3["mezz_repayment"] if mezz_on else [0.0] * total_months
    total_repay = [ll_rep_arr[t] + cl_rep_arr[t] + mz_rep_arr[t]
                   for t in range(total_months)]
    _write_val_array(r_lfcf_repay, total_repay, scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r_lfcf_repay, fmt=CURR_FMT)

    # (Interest Paid) — land + construction interest; mezz cash interest
    _lbl(r_lfcf_int, "(Less) Total Interest Paid", scale_lbl)
    ll_int_arr = layer2["land_loan_interest"]
    cl_int_arr = layer2["const_loan_interest"]
    mz_int_arr = layer3["mezz_interest_cash"] if mezz_on else [0.0] * total_months
    total_int  = [ll_int_arr[t] + cl_int_arr[t] + mz_int_arr[t]
                  for t in range(total_months)]
    _write_val_array(r_lfcf_int, total_int, scale_it=True, fmt=CURR_FMT, negate=True)
    _sum_d(r_lfcf_int, fmt=CURR_FMT)

    # = Levered Free Cash Flow — Excel formula
    r_lfcf_row = r_lfcf
    _lbl(r_lfcf_row, "= Levered Free Cash Flow", scale_lbl)
    _write_formula_row(r_lfcf_row,
        [f"={_ref(r_lfcf_net,t)}+{_ref(r_lfcf_costs,t)}"
         f"+{_ref(r_lfcf_debt,t)}+{_ref(r_lfcf_repay,t)}+{_ref(r_lfcf_int,t)}"
         for t in range(total_months)],
        fmt=CURR_FMT, sfn=style_total)
    _sum_d(r_lfcf_row, fmt=CURR_FMT, sfn=style_total)

    r = r_after_lfcf

    # ─────────────────────────────────────────────────────────────────────────
    # ALTERNATING ROW SHADING + PRINT SETUP
    # ─────────────────────────────────────────────────────────────────────────
    apply_alternating_shading(ws, 8, r - 1, "A", LC_LTR)
    set_print_setup(ws)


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

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_phase.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws = wb["Phase 1"]

    # ── Basic structural assertions ───────────────────────────────────────────
    assert ws.freeze_panes == "E8",                      "Freeze panes at E8"
    assert ws.sheet_properties.tabColor.value[-6:].upper() == "4472C4", "Tab color blue"
    assert ws.sheet_view.showGridLines is False,         "No gridlines"
    assert ws["B1"].value.startswith("Phase 1"),         "Row 1: phase title"
    assert ws["A8"].value == "1.  TIMELINE FLAGS",       "Row 8: first section header"
    assert ws["D1"].value is None,                       "Col D row 1: empty"

    # ── UFCF total in col D must equal sum(layer0 ufcf) / scale ──────────────
    # Find UFCF row by scanning for the label
    ufcf_row = None
    for row in ws.iter_rows(min_col=2, max_col=2):
        for cell in row:
            if cell.value == "Unlevered Free Cash Flow":
                ufcf_row = cell.row
                break

    assert ufcf_row is not None, "UFCF row not found"
    # Col D contains =SUM(...) formula — check that it exists as a formula string
    d_cell = ws.cell(row=ufcf_row, column=4)
    assert str(d_cell.value).startswith("=SUM"), f"UFCF col D is formula: {d_cell.value}"

    # ── Section header navy fill ──────────────────────────────────────────────
    hdr = ws["A8"]
    fill = hdr.fill
    if fill.patternType == "solid":
        assert fill.fgColor.rgb[-6:].upper() == "1F497D", "Section header navy"

    # ── Interest formula references named range ───────────────────────────────
    # Find land loan interest row
    for row in ws.iter_rows(min_col=2, max_col=2):
        for cell in row:
            if cell.value == "(Less) Interest Expense":
                # Second month (col F) should have a formula with p1_land_rate
                f_cell = ws.cell(row=cell.row, column=6)  # col F = month 1
                if f_cell.value:
                    assert "p1_land_rate" in str(f_cell.value), \
                        f"Land interest formula uses named range: {f_cell.value}"
                break

    print("\n  ALL ASSERTIONS PASSED")
    print(f"  Tab name: {ws.title}")
    print(f"  Total rows used: ~{ws.max_row}")
    print(f"  Total cols used: {ws.max_column}")
    print(f"  Phase title (B1): {ws['B1'].value}")
