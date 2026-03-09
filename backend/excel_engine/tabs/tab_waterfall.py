"""
excel_engine.tabs.tab_waterfall
=================================
LP/GP equity waterfall distribution tab.

Public function:
    build_waterfall_tab(wb, config, l4) -> None

Arguments:
    wb     : openpyxl Workbook  (Cover + Config already built)
    config : ProjectConfig
    l4     : dict returned by calculate_layer4()

Column layout (A–F, 6 columns):
    A = 4pt   section flag
    B = 42pt  row label
    C = 18pt  LP column
    D = 18pt  GP column
    E = 18pt  Total / Project
    F = 14pt  % of total distributions

Excel formula strategy
----------------------
- Config-derived inputs (LP%, GP%, pref rate) use named-range formulas
  (=wf_lp_pct etc.) if the Config tab is present; fallback to hardcoded blue.
- Waterfall step amounts (ROC, pref, catch-up, tier shares) are Python-
  calculated hardcoded blue values — the iterative LP/GP waterfall algorithm
  cannot be expressed as simple Excel cell formulas.  These cells carry a
  "Calculated — do not edit" note in col F.
- LP Total and GP Total are Excel SUM formulas across all step rows.
- Grand Total is an Excel formula: =C_lp_total + D_gp_total
- Balance check is an Excel IF formula referencing the Grand Total and
  Gross Distributions cells (no hardcoded floats).
- % of total column uses Excel division formulas.
- Returns Summary LP/GP IRR and EM are hardcoded (XIRR would need monthly
  arrays which are not on this tab).  Project IRR/EM are derived by summing
  lp_cash_flows + gp_cash_flows from l4.

Tab color: purple (#7030A0, per EXCEL_SPEC.md)
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openpyxl.styles import Alignment, Border, Side

from excel_engine.formatting.styles import (
    NAVY,
    WHITE,
    _fill,
    _font,
    _thick_top_border,
    style_formula,
    style_input,
    style_link,
    style_section_header,
    style_total,
    style_warning,
)
from excel_engine.formatting.templates import apply_section_header, apply_spacer_row

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig

# ── Constants ─────────────────────────────────────────────────────────────────
_TAB_COLOR   = "7030A0"   # purple (EXCEL_SPEC.md)
_N_COLS      = 6          # A–F
_DATA_ROW_HT = 15
_SPACER_HT   = 6

# Number formats
_FMT_DOLLAR  = '$#,##0;($#,##0);"-"'
_FMT_PCT     = "0.0%"
_FMT_MULT    = '0.00"x"'
_FMT_MONTHS  = "0"
_FMT_YEARS   = "0.0"
_FMT_PCT_TOT = "0.0%"

# Column indices
_COL_A, _COL_B, _COL_C, _COL_D, _COL_E, _COL_F = 1, 2, 3, 4, 5, 6
# C = LP, D = GP, E = Total,  F = % of Total


# ── Low-level helpers ─────────────────────────────────────────────────────────

def _sub_hdr(ws, row: int, lp="LP Amount", gp="GP Amount",
             total="Total", pct="% of Total") -> None:
    """Write column sub-header row (grey 9pt bold, centered)."""
    for col, txt in [(_COL_C, lp), (_COL_D, gp), (_COL_E, total), (_COL_F, pct)]:
        c = ws.cell(row=row, column=col, value=txt)
        c.font      = _font(9, bold=True, color="404040")
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[row].height = 14


def _lbl(ws, row: int, text: str, bold: bool = False,
         indent: int = 0) -> None:
    """Write label in col B."""
    prefix = "  " * indent
    c = ws.cell(row=row, column=_COL_B, value=prefix + text)
    c.font      = _font(10, bold=bold)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = _DATA_ROW_HT


def _calc_val(ws, row: int, col: int, value, fmt: str = _FMT_DOLLAR,
              bold: bool = False) -> None:
    """
    Write a Python-calculated value: blue text (style_input).
    Used for waterfall step amounts that cannot be Excel formulas.
    """
    c = ws.cell(row=row, column=col, value=value)
    style_input(c, fmt)
    if bold:
        c.font = _font(10, bold=True, color="0000FF")
    c.alignment = Alignment(horizontal="right", vertical="center")


def _cfg_val(ws, row: int, col: int, formula: str, fallback,
             fmt: str, config_exists: bool) -> None:
    """
    Write a green cross-sheet formula if Config tab exists, else blue fallback.
    """
    if config_exists:
        c = ws.cell(row=row, column=col, value=formula)
        style_link(c, fmt)
    else:
        c = ws.cell(row=row, column=col, value=fallback)
        style_input(c, fmt)
    c.alignment = Alignment(horizontal="right", vertical="center")


def _fml_val(ws, row: int, col: int, formula: str, fmt: str) -> None:
    """Write a black Excel formula (derived/calculated on this sheet)."""
    c = ws.cell(row=row, column=col, value=formula)
    style_formula(c, fmt)
    c.alignment = Alignment(horizontal="right", vertical="center")


def _total_val(ws, row: int, col: int, value_or_formula,
               fmt: str = _FMT_DOLLAR) -> None:
    """Bold black with thick top border (total row)."""
    c = ws.cell(row=row, column=col, value=value_or_formula)
    style_total(c, fmt)
    c.alignment = Alignment(horizontal="right", vertical="center")


def _note(ws, row: int, text: str, color: str = "808080") -> None:
    """Write small grey note in col F."""
    c = ws.cell(row=row, column=_COL_F, value=text)
    c.font      = _font(9, color=color)
    c.alignment = Alignment(horizontal="left", vertical="center")


def _pct_formula(ws, row: int, num_col: int, den_row: int) -> None:
    """
    Write Excel % formula in col F:  =num / den_row_total_E
    Shows each step's share of grand total distributions.
    """
    c = ws.cell(row=row, column=_COL_F,
                value=f"=IF(E{den_row}=0,0,{chr(64+num_col)}{row}/E{den_row})")
    style_formula(c, _FMT_PCT_TOT)
    c.alignment = Alignment(horizontal="right", vertical="center")


# ── Public function ───────────────────────────────────────────────────────────

def build_waterfall_tab(
    wb,
    config: "ProjectConfig",
    l4: dict,
) -> None:
    """
    Create (or overwrite) the Waterfall worksheet in wb.

    Parameters
    ----------
    wb     : openpyxl Workbook
    config : ProjectConfig   (for waterfall rules and named range fallbacks)
    l4     : dict returned by calculate_layer4()
    """
    from excel_engine.utils.irr import calculate_irr, equity_multiple

    # ── Worksheet setup ───────────────────────────────────────────────────────
    if "Waterfall" in wb.sheetnames:
        del wb["Waterfall"]
    ws = wb.create_sheet("Waterfall")
    ws.sheet_properties.tabColor = _TAB_COLOR
    ws.sheet_view.showGridLines  = False

    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 42
    ws.column_dimensions["C"].width = 18   # LP
    ws.column_dimensions["D"].width = 18   # GP
    ws.column_dimensions["E"].width = 18   # Total
    ws.column_dimensions["F"].width = 14   # % of Total

    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0

    # ── Convenience flags ─────────────────────────────────────────────────────
    config_exists = "Config" in wb.sheetnames
    wf            = config.waterfall
    r             = 1     # row pointer

    # Accumulators for SUM formulas (track rows where step amounts are written)
    lp_step_rows: list[int] = []   # col C rows with LP step amounts
    gp_step_rows: list[int] = []   # col D rows with GP step amounts

    # Pre-compute project-level metrics (sum of LP + GP CFs = total equity CF)
    proj_cf  = [a + b for a, b in zip(l4["lp_cash_flows"], l4["gp_cash_flows"])]
    proj_irr = calculate_irr(proj_cf)
    proj_em  = equity_multiple(proj_cf)

    # ── Internal helpers that close over ws, r, config_exists ─────────────────
    def _sec(text: str) -> None:
        nonlocal r
        apply_section_header(ws, r, text, col_span=_N_COLS, start_col="A")
        r += 1

    def _sp() -> None:
        nonlocal r
        apply_spacer_row(ws, r)
        r += 1

    def _col_hdrs(lp="LP Amount", gp="GP Amount",
                  total="Total", pct="% of Total") -> None:
        nonlocal r
        _sub_hdr(ws, r, lp, gp, total, pct)
        r += 1

    # ── Title block (rows 1–5) ─────────────────────────────────────────────────
    ws.row_dimensions[r].height = 32
    title = ws.cell(row=r, column=_COL_A,
                    value="LP/GP EQUITY WATERFALL DISTRIBUTION")
    title.font      = _font(18, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("A1:F1")
    for c_ in range(2, _N_COLS + 1):
        ws.cell(row=r, column=c_).fill = _fill(NAVY)
    r += 1

    ws.row_dimensions[r].height = 16
    sub = ws.cell(row=r, column=_COL_A, value=config.project_name)
    sub.font      = _font(11, color=WHITE)
    sub.fill      = _fill(NAVY)
    sub.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("A2:F2")
    for c_ in range(2, _N_COLS + 1):
        ws.cell(row=r, column=c_).fill = _fill(NAVY)
    r += 1

    for _ in range(3):          # rows 3–5: navy padding
        ws.row_dimensions[r].height = 8
        for c_ in range(1, _N_COLS + 1):
            ws.cell(row=r, column=c_).fill = _fill(NAVY)
        r += 1

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 1 — CAPITAL STRUCTURE
    # ══════════════════════════════════════════════════════════════════════════
    _sec("1.  CAPITAL STRUCTURE")
    _col_hdrs("LP Amount", "GP Amount", "Total", "% Share")

    # Total Equity Required
    r_cap_lp = r          # remember for later formulas
    _lbl(ws, r, "Total Equity Required")
    _calc_val(ws, r, _COL_C, l4["lp_invested"])
    _calc_val(ws, r, _COL_D, l4["gp_invested"])
    _calc_val(ws, r, _COL_E, l4["total_invested"], bold=True)
    # % share: LP invested / total, GP invested / total
    _fml_val(ws, r, _COL_F, f"=C{r}/E{r}", _FMT_PCT_TOT)
    r += 1

    # LP equity % — formula from Config if available
    _lbl(ws, r, "LP Equity Share (%)", indent=1)
    _cfg_val(ws, r, _COL_C, "=wf_lp_pct", wf.lp_equity_pct,
             _FMT_PCT, config_exists)
    r += 1

    # GP equity %
    _lbl(ws, r, "GP Equity Share (%)", indent=1)
    _cfg_val(ws, r, _COL_D, "=wf_gp_pct", wf.gp_equity_pct,
             _FMT_PCT, config_exists)
    r += 1

    _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 2 — TOTAL PROFIT AVAILABLE
    # ══════════════════════════════════════════════════════════════════════════
    _sec("2.  TOTAL PROFIT AVAILABLE FOR DISTRIBUTION")

    r_gross_dist = r
    _lbl(ws, r, "Gross Distributions (sum of positive cash flows)")
    _calc_val(ws, r, _COL_E, l4["total_distributed"])
    r += 1

    _lbl(ws, r, "Less: Total Equity Invested (Return of Capital)", indent=1)
    _calc_val(ws, r, _COL_E, -l4["total_invested"])
    r += 1

    r_net_profit = r
    _lbl(ws, r, "Net Profit Available for Distribution", bold=True)
    _fml_val(ws, r, _COL_E,
             f"=E{r_gross_dist}+E{r_gross_dist+1}",
             _FMT_DOLLAR)
    r += 1

    _lbl(ws, r, "Hold Period (months)")
    _calc_val(ws, r, _COL_E, l4["hold_months"], _FMT_MONTHS)
    r += 1

    r_hold_yrs = r
    _lbl(ws, r, "Hold Period (years)")
    _calc_val(ws, r, _COL_E, round(l4["hold_years"], 2), _FMT_YEARS)
    r += 1

    _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 3 — STEP 1: RETURN OF CAPITAL
    # ══════════════════════════════════════════════════════════════════════════
    _sec("3.  STEP 1 \u2014 RETURN OF CAPITAL")
    _col_hdrs()

    r_roc_lp = r
    _lbl(ws, r, "LP Return of Capital")
    _calc_val(ws, r, _COL_C, l4["lp_roc"])
    _note(ws, r, "Calculated \u2014 do not edit")
    lp_step_rows.append(r)
    r += 1

    r_roc_gp = r
    _lbl(ws, r, "GP Return of Capital")
    _calc_val(ws, r, _COL_D, l4["gp_roc"])
    gp_step_rows.append(r)
    r += 1

    _lbl(ws, r, "Subtotal \u2014 Return of Capital", bold=True)
    _fml_val(ws, r, _COL_C, f"=C{r_roc_lp}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_D, f"=D{r_roc_gp}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_E, f"=C{r}+D{r}",  _FMT_DOLLAR)
    r += 1

    _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 4 — STEP 2: PREFERRED RETURN
    # ══════════════════════════════════════════════════════════════════════════
    _sec("4.  STEP 2 \u2014 PREFERRED RETURN")

    _lbl(ws, r, "Preferred Return Rate (Annual)")
    _cfg_val(ws, r, _COL_C, "=wf_pref_rate", wf.preferred_return_rate,
             _FMT_PCT, config_exists)
    _note(ws, r, f"Compounding: {wf.preferred_return_compounding}")
    r += 1

    _lbl(ws, r, "Total Preferred Return Accrued")
    _calc_val(ws, r, _COL_E, l4["pref_total"])
    _note(ws, r, "Calculated \u2014 do not edit")
    r += 1

    _col_hdrs()

    r_pref_lp = r
    _lbl(ws, r, "LP Preferred Return")
    _calc_val(ws, r, _COL_C, l4["lp_pref"])
    _note(ws, r, "Calculated \u2014 do not edit")
    lp_step_rows.append(r)
    r += 1

    r_pref_gp = r
    _lbl(ws, r, "GP Preferred Return")
    _calc_val(ws, r, _COL_D, l4["gp_pref"])
    gp_step_rows.append(r)
    r += 1

    _lbl(ws, r, "Subtotal \u2014 Preferred Return", bold=True)
    _fml_val(ws, r, _COL_C, f"=C{r_pref_lp}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_D, f"=D{r_pref_gp}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_E, f"=C{r}+D{r}",   _FMT_DOLLAR)
    r += 1

    _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 5 — STEP 3: GP CATCH-UP
    # ══════════════════════════════════════════════════════════════════════════
    if wf.gp_catchup_enabled:
        _sec("5.  STEP 3 \u2014 GP CATCH-UP")

        _lbl(ws, r, "GP Catch-up Rate (GP receives this % of pool)")
        _cfg_val(ws, r, _COL_D, "=wf_gp_catchup_pct",
                 wf.gp_catchup_pct, _FMT_PCT, config_exists)
        r += 1

        _lbl(ws, r, "Tier 1 GP Target (catch-up ends at this GP% of all distributions)")
        if wf.tiers:
            _calc_val(ws, r, _COL_D, wf.tiers[0].gp_split, _FMT_PCT)
        r += 1

        _col_hdrs("LP Share", "GP Catch-up", "Total")

        r_cu_lp = r
        _lbl(ws, r, "LP Share During Catch-up")
        _calc_val(ws, r, _COL_C, l4["lp_catchup"])
        _note(ws, r, "Calculated \u2014 do not edit")
        lp_step_rows.append(r)
        r += 1

        r_cu_gp = r
        _lbl(ws, r, "GP Catch-up Distributions")
        _calc_val(ws, r, _COL_D, l4["gp_catchup"])
        gp_step_rows.append(r)
        r += 1

        _lbl(ws, r, "Subtotal \u2014 Catch-up Step", bold=True)
        _fml_val(ws, r, _COL_C, f"=C{r_cu_lp}", _FMT_DOLLAR)
        _fml_val(ws, r, _COL_D, f"=D{r_cu_gp}", _FMT_DOLLAR)
        _fml_val(ws, r, _COL_E, f"=C{r}+D{r}",  _FMT_DOLLAR)
        r += 1

        _sp()
    else:
        _sec("5.  STEP 3 \u2014 GP CATCH-UP  (N/A \u2014 DISABLED)")
        _lbl(ws, r, "GP Catch-up is disabled for this project.")
        r += 1
        _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTIONS 6–8 — TIER DISTRIBUTIONS (Steps 4, 5, 6)
    # ══════════════════════════════════════════════════════════════════════════
    step_num    = 4
    section_num = 6

    for i, tier in enumerate(wf.tiers):
        td = (l4["tier_distributions"][i]
              if i < len(l4["tier_distributions"])
              else {"lp_share": 0.0, "gp_share": 0.0})

        # Build hurdle description for header
        parts = []
        if tier.em_hurdle is not None:
            parts.append(f"EM \u2264 {tier.em_hurdle:.2f}x")
        if tier.irr_hurdle is not None:
            parts.append(f"IRR \u2264 {tier.irr_hurdle:.0%}")
        if not parts:
            parts.append("Residual")
        hurdle_desc = " & ".join(parts)

        _sec(f"{section_num}.  STEP {step_num} \u2014 TIER {i+1}  ({hurdle_desc})")

        # Hurdle parameters
        if tier.em_hurdle is not None:
            _lbl(ws, r, "EM Hurdle", indent=1)
            _calc_val(ws, r, _COL_C, tier.em_hurdle, _FMT_MULT)
            r += 1
        if tier.irr_hurdle is not None:
            _lbl(ws, r, "IRR Hurdle", indent=1)
            _calc_val(ws, r, _COL_C, tier.irr_hurdle, _FMT_PCT)
            r += 1

        _lbl(ws, r, "LP Split / GP Split", indent=1)
        _calc_val(ws, r, _COL_C, tier.lp_split, _FMT_PCT)
        _calc_val(ws, r, _COL_D, tier.gp_split, _FMT_PCT)
        r += 1

        _col_hdrs()

        r_t_lp = r
        _lbl(ws, r, f"LP Share \u2014 Tier {i+1}")
        _calc_val(ws, r, _COL_C, td["lp_share"])
        _note(ws, r, "Calculated \u2014 do not edit")
        lp_step_rows.append(r)
        r += 1

        r_t_gp = r
        _lbl(ws, r, f"GP Share \u2014 Tier {i+1}")
        _calc_val(ws, r, _COL_D, td["gp_share"])
        gp_step_rows.append(r)
        r += 1

        _lbl(ws, r, f"Subtotal \u2014 Tier {i+1}", bold=True)
        _fml_val(ws, r, _COL_C, f"=C{r_t_lp}", _FMT_DOLLAR)
        _fml_val(ws, r, _COL_D, f"=D{r_t_gp}", _FMT_DOLLAR)
        _fml_val(ws, r, _COL_E, f"=C{r}+D{r}", _FMT_DOLLAR)
        r += 1

        _sp()
        step_num    += 1
        section_num += 1

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 9 — TOTAL DISTRIBUTIONS
    # ══════════════════════════════════════════════════════════════════════════
    _sec(f"{section_num}.  TOTAL DISTRIBUTIONS")
    _col_hdrs()

    # LP Total — Excel SUM across all step rows
    lp_sum = "+".join(f"C{rr}" for rr in lp_step_rows)
    r_lp_total = r
    _lbl(ws, r, "LP Total Distributions", bold=True)
    _total_val(ws, r, _COL_C, f"={lp_sum}")
    r += 1

    # GP Total — Excel SUM across all step rows
    gp_sum = "+".join(f"D{rr}" for rr in gp_step_rows)
    r_gp_total = r
    _lbl(ws, r, "GP Total Distributions", bold=True)
    _total_val(ws, r, _COL_D, f"={gp_sum}")
    r += 1

    # Grand Total — Excel formula
    r_grand = r
    _lbl(ws, r, "Grand Total Distributed", bold=True)
    _fml_val(ws, r, _COL_C, f"=C{r_lp_total}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_D, f"=D{r_gp_total}", _FMT_DOLLAR)
    _total_val(ws, r, _COL_E, f"=C{r_lp_total}+D{r_gp_total}")
    r += 1

    # % of total column — LP and GP shares (formulas)
    _lbl(ws, r, "LP Share of Total Distributions", indent=1)
    _fml_val(ws, r, _COL_C,
             f"=IF(E{r_grand}=0,0,C{r_lp_total}/E{r_grand})", _FMT_PCT_TOT)
    _lbl(ws, r, "  GP Share of Total Distributions")
    _fml_val(ws, r, _COL_D,
             f"=IF(E{r_grand}=0,0,D{r_gp_total}/E{r_grand})", _FMT_PCT_TOT)
    r += 1

    # Balance check — Excel IF formula referencing cells (no hardcoded floats)
    _lbl(ws, r, "Balance Check (Grand Total = Gross Distributions?)")
    chk = ws.cell(row=r, column=_COL_E,
                  value=f'=IF(ABS(E{r_grand}-E{r_gross_dist})<1,"PASS","FAIL")')
    style_formula(chk)
    chk.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[r].height = _DATA_ROW_HT
    r += 1

    _sp()

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 10 — RETURNS SUMMARY
    # ══════════════════════════════════════════════════════════════════════════
    section_num += 1
    _sec(f"{section_num}.  RETURNS SUMMARY")
    _sub_hdr(ws, r, "LP", "GP", "Project (Total Equity)", "")
    r += 1

    # IRR row
    _lbl(ws, r, "IRR (Annual, Levered)")
    _calc_val(ws, r, _COL_C, l4["lp_irr"],  _FMT_PCT)
    _calc_val(ws, r, _COL_D, l4["gp_irr"],  _FMT_PCT)
    if proj_irr is not None:
        _calc_val(ws, r, _COL_E, proj_irr, _FMT_PCT)
    else:
        _note(ws, r, "N/A", color="808080")
    _note(ws, r, "XIRR of allocated monthly CFs")
    r += 1

    # Equity Multiple row
    _lbl(ws, r, "Equity Multiple (Total Dist / Total Invested)")
    _calc_val(ws, r, _COL_C, l4["lp_em"],  _FMT_MULT)
    _calc_val(ws, r, _COL_D, l4["gp_em"],  _FMT_MULT)
    if proj_em is not None:
        _calc_val(ws, r, _COL_E, proj_em, _FMT_MULT)
    r += 1

    # Net profit per investor
    _sp()
    _lbl(ws, r, "Total Distributions", bold=True)
    _fml_val(ws, r, _COL_C, f"=C{r_lp_total}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_D, f"=D{r_gp_total}", _FMT_DOLLAR)
    _fml_val(ws, r, _COL_E, f"=E{r_grand}",    _FMT_DOLLAR)
    r += 1

    _lbl(ws, r, "Less: Capital Contributed")
    _calc_val(ws, r, _COL_C, -l4["lp_invested"])
    _calc_val(ws, r, _COL_D, -l4["gp_invested"])
    _calc_val(ws, r, _COL_E, -l4["total_invested"])
    r += 1

    _lbl(ws, r, "Net Profit to Investor", bold=True)
    _total_val(ws, r, _COL_C,
               f"=C{r-2}+C{r-1}")
    _total_val(ws, r, _COL_D,
               f"=D{r-2}+D{r-1}")
    _total_val(ws, r, _COL_E,
               f"=E{r-2}+E{r-1}")
    r += 1

    # Verification cross-check: EM = Total / Invested
    _sp()
    _lbl(ws, r, "EM Verification: Total Dist / Capital Invested", indent=1)
    # LP EM check
    _fml_val(ws, r, _COL_C,
             f"=IF(C{r_cap_lp}=0,0,C{r_lp_total}/C{r_cap_lp})",
             _FMT_MULT)
    # GP EM check
    _fml_val(ws, r, _COL_D,
             f"=IF(D{r_cap_lp}=0,0,D{r_gp_total}/D{r_cap_lp})",
             _FMT_MULT)
    _note(ws, r, "Must equal Equity Multiple row above")
    r += 1

    _sp()


# ── Self-test ─────────────────────────────────────────────────────────────────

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
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_config import build_config_tab
    from excel_engine.tabs.tab_phase import build_phase_tab
    from excel_engine.tabs.tab_consolidated import build_consolidated_tab
    from excel_engine.utils.date_utils import total_model_months
    from excel_engine.utils.irr import calculate_irr, equity_multiple

    config = ProjectConfig()
    wb     = Workbook()
    register_styles(wb)
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    n     = total_model_months(config)
    phase = config.phases[0]
    wf    = config.waterfall

    l0 = calculate_layer0(phase, config.model_start_date, n)
    l2 = calculate_layer2(l0, phase, config.model_start_date, n)
    l3 = calculate_layer3(l2["levered_free_cash_flow"], phase, config.model_start_date, n)
    l4 = calculate_layer4(l3["common_lfcf"], wf, wf.lp_equity_pct, wf.gp_equity_pct)

    build_cover_tab(wb, config)
    build_config_tab(wb, config)
    build_phase_tab(wb, phase, l0, l2, l3, config.model_start_date, n, phase_num=1)
    build_consolidated_tab(wb, config, [{"phase_num": 1}], n)
    build_waterfall_tab(wb, config, l4)

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_waterfall.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws = wb["Waterfall"]
    print(f"  Waterfall rows: {ws.max_row}")

    # ── Structural assertions ─────────────────────────────────────────────────
    assert ws.sheet_properties.tabColor.value.upper()[-6:] == _TAB_COLOR.upper(), "Tab color"
    assert ws.cell(row=1, column=_COL_A).value == "LP/GP EQUITY WATERFALL DISTRIBUTION"

    def _find_row(keyword: str) -> int:
        """Return first row where col A or B contains keyword."""
        for rr in range(1, ws.max_row + 1):
            for c_ in [_COL_A, _COL_B]:
                v = ws.cell(row=rr, column=c_).value or ""
                if keyword in str(v):
                    return rr
        raise AssertionError(f"Row containing '{keyword}' not found")

    cap_hdr    = _find_row("CAPITAL STRUCTURE")
    returns_hdr = _find_row("RETURNS SUMMARY")
    balance_row = _find_row("Balance Check")
    print(f"  Capital Structure header: row {cap_hdr}")
    print(f"  Returns Summary header:   row {returns_hdr}")
    print(f"  Balance check row:        row {balance_row}")

    # Balance check must be an Excel IF formula referencing cells (not float literals)
    chk_val = ws.cell(row=balance_row, column=_COL_E).value
    assert str(chk_val).startswith("=IF"), f"Balance check must be =IF formula; got: {chk_val}"
    assert "E" in chk_val and "." not in chk_val, \
        f"Balance check must reference cells only (no hardcoded floats); got: {chk_val}"
    print(f"  Balance check formula: {chk_val}")

    # LP% and GP% must use named range formulas (Config tab present)
    lp_pct_val = None
    gp_pct_val = None
    for rr in range(cap_hdr, cap_hdr + 8):
        b = ws.cell(row=rr, column=_COL_B).value or ""
        if "LP Equity Share" in str(b):
            lp_pct_val = ws.cell(row=rr, column=_COL_C).value
        if "GP Equity Share" in str(b):
            gp_pct_val = ws.cell(row=rr, column=_COL_D).value
    assert lp_pct_val == "=wf_lp_pct", f"LP% should be =wf_lp_pct formula; got: {lp_pct_val}"
    assert gp_pct_val == "=wf_gp_pct", f"GP% should be =wf_gp_pct formula; got: {gp_pct_val}"
    print(f"  LP% formula: {lp_pct_val}")
    print(f"  GP% formula: {gp_pct_val}")

    # LP Total and GP Total must be Excel SUM formulas (not hardcoded values)
    lp_total_found = gp_total_found = False
    for rr in range(1, ws.max_row + 1):
        b = ws.cell(row=rr, column=_COL_B).value or ""
        if "LP Total Distributions" in str(b):
            v = ws.cell(row=rr, column=_COL_C).value
            assert str(v).startswith("="), f"LP Total must be Excel formula; got: {v}"
            lp_total_found = True
        if "GP Total Distributions" in str(b):
            v = ws.cell(row=rr, column=_COL_D).value
            assert str(v).startswith("="), f"GP Total must be Excel formula; got: {v}"
            gp_total_found = True
    assert lp_total_found, "LP Total Distributions row not found"
    assert gp_total_found, "GP Total Distributions row not found"
    print("  LP/GP totals: Excel formulas confirmed")

    # Grand Total must be Excel formula
    grand_found = False
    for rr in range(1, ws.max_row + 1):
        b = ws.cell(row=rr, column=_COL_B).value or ""
        if "Grand Total" in str(b):
            v = ws.cell(row=rr, column=_COL_E).value
            assert str(v).startswith("="), f"Grand Total must be Excel formula; got: {v}"
            grand_found = True
            break
    assert grand_found, "Grand Total row not found"
    print("  Grand Total: Excel formula confirmed")

    # ── Math verification: cross-check vs Layer 4 Python output ──────────────
    print("\n  MATH VERIFICATION (vs Layer 4 Python output):")

    # Waterfall step amounts — read from the cells and verify against l4
    def _find_col_val(keyword: str, col: int) -> float:
        for rr in range(1, ws.max_row + 1):
            v = ws.cell(row=rr, column=_COL_B).value or ""
            if keyword in str(v):
                return ws.cell(row=rr, column=col).value
        raise AssertionError(f"Row '{keyword}' not found")

    lp_roc_cell = _find_col_val("LP Return of Capital", _COL_C)
    gp_roc_cell = _find_col_val("GP Return of Capital", _COL_D)
    lp_pref_cell = _find_col_val("LP Preferred Return", _COL_C)
    gp_pref_cell = _find_col_val("GP Preferred Return", _COL_D)

    tol = 1.0   # $1 rounding tolerance
    assert abs(lp_roc_cell  - l4["lp_roc"])  < tol, f"LP ROC: {lp_roc_cell:,.0f} != {l4['lp_roc']:,.0f}"
    assert abs(gp_roc_cell  - l4["gp_roc"])  < tol, f"GP ROC: {gp_roc_cell:,.0f} != {l4['gp_roc']:,.0f}"
    assert abs(lp_pref_cell - l4["lp_pref"]) < tol, f"LP Pref: {lp_pref_cell:,.0f} != {l4['lp_pref']:,.0f}"
    assert abs(gp_pref_cell - l4["gp_pref"]) < tol, f"GP Pref: {gp_pref_cell:,.0f} != {l4['gp_pref']:,.0f}"

    print(f"    LP ROC:   ${lp_roc_cell:>14,.0f}  (L4: ${l4['lp_roc']:>14,.0f})  OK")
    print(f"    GP ROC:   ${gp_roc_cell:>14,.0f}  (L4: ${l4['gp_roc']:>14,.0f})  OK")
    print(f"    LP Pref:  ${lp_pref_cell:>14,.0f}  (L4: ${l4['lp_pref']:>14,.0f})  OK")
    print(f"    GP Pref:  ${gp_pref_cell:>14,.0f}  (L4: ${l4['gp_pref']:>14,.0f})  OK")

    if wf.gp_catchup_enabled:
        lp_cu = _find_col_val("LP Share During Catch-up", _COL_C)
        gp_cu = _find_col_val("GP Catch-up Distributions", _COL_D)
        assert abs(lp_cu - l4["lp_catchup"]) < tol
        assert abs(gp_cu - l4["gp_catchup"]) < tol
        print(f"    LP Catchup: ${lp_cu:>12,.0f}  (L4: ${l4['lp_catchup']:>12,.0f})  OK")
        print(f"    GP Catchup: ${gp_cu:>12,.0f}  (L4: ${l4['gp_catchup']:>12,.0f})  OK")

    for i, td in enumerate(l4["tier_distributions"]):
        tier_lp = _find_col_val(f"LP Share \u2014 Tier {i+1}", _COL_C)
        tier_gp = _find_col_val(f"GP Share \u2014 Tier {i+1}", _COL_D)
        assert abs(tier_lp - td["lp_share"]) < tol
        assert abs(tier_gp - td["gp_share"]) < tol
        print(f"    Tier {i+1} LP: ${tier_lp:>12,.0f}  GP: ${tier_gp:>12,.0f}  OK")

    # IRR and EM in Returns Summary
    irr_lp_cell  = _find_col_val("IRR (Annual", _COL_C)
    irr_gp_cell  = _find_col_val("IRR (Annual", _COL_D)
    em_lp_cell   = _find_col_val("Equity Multiple", _COL_C)
    em_gp_cell   = _find_col_val("Equity Multiple", _COL_D)
    assert l4["lp_irr"] is not None and abs(irr_lp_cell - l4["lp_irr"]) < 0.001
    assert l4["gp_irr"] is not None and abs(irr_gp_cell - l4["gp_irr"]) < 0.001
    assert l4["lp_em"]  is not None and abs(em_lp_cell  - l4["lp_em"])  < 0.01
    assert l4["gp_em"]  is not None and abs(em_gp_cell  - l4["gp_em"])  < 0.01

    print(f"\n    LP IRR:  {irr_lp_cell:.2%}  (L4: {l4['lp_irr']:.2%})  OK")
    print(f"    GP IRR:  {irr_gp_cell:.2%}  (L4: {l4['gp_irr']:.2%})  OK")
    print(f"    LP EM:   {em_lp_cell:.3f}x  (L4: {l4['lp_em']:.3f}x)  OK")
    print(f"    GP EM:   {em_gp_cell:.3f}x  (L4: {l4['gp_em']:.3f}x)  OK")

    # Project IRR/EM
    proj_cf   = [a + b for a, b in zip(l4["lp_cash_flows"], l4["gp_cash_flows"])]
    proj_irr  = calculate_irr(proj_cf)
    proj_em_v = equity_multiple(proj_cf)
    proj_irr_cell = _find_col_val("IRR (Annual", _COL_E)
    proj_em_cell  = _find_col_val("Equity Multiple", _COL_E)
    if proj_irr is not None:
        assert abs(proj_irr_cell - proj_irr) < 0.001, \
            f"Project IRR cell {proj_irr_cell:.2%} != Python {proj_irr:.2%}"
        print(f"    Project IRR: {proj_irr_cell:.2%}  (L4 sum: {proj_irr:.2%})  OK")
    if proj_em_v is not None:
        assert abs(proj_em_cell - proj_em_v) < 0.01, \
            f"Project EM cell {proj_em_cell:.3f}x != Python {proj_em_v:.3f}x"
        print(f"    Project EM:  {proj_em_cell:.3f}x  (L4 sum: {proj_em_v:.3f}x)  OK")

    print("\n  ALL ASSERTIONS PASSED")
    print(f"\n  LP: ${l4['lp_total']:,.0f}  ({l4['lp_irr']:.1%} IRR,  {l4['lp_em']:.2f}x EM)")
    print(f"  GP: ${l4['gp_total']:,.0f}  ({l4['gp_irr']:.1%} IRR, {l4['gp_em']:.2f}x EM)")
    print(f"  Project levered IRR: {proj_irr:.1%}  EM: {proj_em_v:.2f}x")
