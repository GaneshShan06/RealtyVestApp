"""
excel_engine.tabs.tab_config
==============================
Config (assumptions) tab builder — all user inputs in one place.

Public function:
    build_config_tab(wb, config) -> None

All user-input cells use the input_cell style (blue text, Calibri 10pt).
All labels are black. Key assumption cells use named ranges.
Tab color: dark navy.

Column layout:
    A (col 1):  4   width — margin
    B (col 2):  32  width — row label
    C (col 3):  12  width — units hint  /  table col 1
    D (col 4):  22  width — primary value (input)  /  table col 2
    E (col 5):  14  width — note / hint  /  table col 3
    F (col 6):  14  width — table col 4
    G (col 7):  14  width — table col 5

Sections:
    1.  GENERAL PROJECT INFO
    2.  REGION & TAX SETTINGS (Phase 1 defaults)
    3.  PHASE CONFIGURATION
    4.  UNIT MIX (per phase)
    5.  DEPOSIT STRUCTURE (per phase)
    6.  TIMING (per phase)
    7.  COSTS (per phase)
    8.  FINANCING (per phase)
    9.  WATERFALL
    10. SENSITIVITY
    11. CELL COLOR LEGEND
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openpyxl.styles import Alignment
from openpyxl.workbook.defined_name import DefinedName

from excel_engine.formatting.styles import (
    BLUE_INPUT,
    GREEN_LINK,
    NAVY,
    RED_WARNING,
    WHITE,
    YELLOW_FILL,
    _fill,
    _font,
    style_column_header,
    style_formula,
    style_input,
    style_section_header,
    style_total,
)
from excel_engine.formatting.templates import apply_section_header, apply_spacer_row

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig

# ── Format strings ────────────────────────────────────────────────────────────
from excel_engine.formatting.styles import (
    CURRENCY_THOUSANDS,
    DATE_FORMAT,
    INTEGER_FORMAT,
    IRR_FORMAT,
    MULTIPLE_FORMAT,
    PERCENTAGE,
    SF_FORMAT,
)

# ── Column index constants ────────────────────────────────────────────────────
COL_LABEL  = 2   # B
COL_UNITS  = 3   # C
COL_VALUE  = 4   # D
COL_NOTE   = 5   # E
COL_TBL2   = 5   # E  (table: 2nd value col)
COL_TBL3   = 6   # F  (table: 3rd value col)
COL_TBL4   = 7   # G  (table: 4th value col)
COL_TBL5   = 8   # H  (table: 5th value col)

N_SPAN = 7   # total columns A-G for section headers


# ──────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ──────────────────────────────────────────────────────────────────────────────

def _label(ws, row, text: str) -> None:
    """Write a plain black 10pt label in column B."""
    cell       = ws.cell(row=row, column=COL_LABEL, value=text)
    cell.font  = _font(10)
    cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = 15


def _units(ws, row, text: str) -> None:
    """Write grey 9pt units hint in column C."""
    cell       = ws.cell(row=row, column=COL_UNITS, value=text)
    cell.font  = _font(9, color="808080")
    cell.alignment = Alignment(horizontal="left", vertical="center")


def _note(ws, row, text: str, col: int = COL_NOTE) -> None:
    """Write grey italic 9pt note in column E."""
    cell            = ws.cell(row=row, column=col, value=text)
    cell.font       = _font(9, color="9E9E9E")
    cell.alignment  = Alignment(horizontal="left", vertical="center")


def _input_row(ws, row, label, value, units="", note="", fmt=None) -> int:
    """
    Write a standard input row: label | units | value (blue) | note.
    Returns the same row number.
    """
    _label(ws, row, label)
    if units:
        _units(ws, row, units)
    cell = ws.cell(row=row, column=COL_VALUE, value=value)
    style_input(cell, fmt)
    if note:
        _note(ws, row, note)
    return row


def _define_name(wb, name: str, ws_title: str, row: int, col: int = COL_VALUE) -> None:
    """Register an openpyxl DefinedName (named range) pointing to a single cell."""
    from openpyxl.utils import get_column_letter
    col_letter = get_column_letter(col)
    attr_text  = f"'{ws_title}'!${col_letter}${row}"
    try:
        dn = DefinedName(name, attr_text=attr_text)
        wb.defined_names.add(dn)
    except Exception:
        pass  # duplicate name — skip


def _section(ws, row, text: str) -> int:
    """Write a navy section header spanning cols A-G, return next row."""
    apply_section_header(ws, row, text, col_span=N_SPAN, start_col="A")
    return row + 1


def _spacer(ws, row) -> int:
    """Write a spacer row, return next row."""
    apply_spacer_row(ws, row)
    return row + 1


# ──────────────────────────────────────────────────────────────────────────────
# Section writers
# ──────────────────────────────────────────────────────────────────────────────

def _write_tab_header(ws, row: int) -> int:
    """Rows 1-3: navy title banner + hint + spacer."""
    # Background strip rows 1-2
    for r in range(1, 3):
        for c in range(1, N_SPAN + 2):
            ws.cell(row=r, column=c).fill = _fill(NAVY)

    ws.row_dimensions[1].height = 30
    title           = ws.cell(row=1, column=COL_LABEL, value="CONFIG \u2014 Assumptions & Inputs")
    title.font      = _font(14, bold=True, color=WHITE)
    title.fill      = _fill(NAVY)
    title.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(f"B1:H1")

    ws.row_dimensions[2].height = 16
    hint            = ws.cell(row=2, column=COL_LABEL,
                               value="Blue cells are editable inputs.  "
                                     "Do not edit black or green cells.")
    hint.font       = _font(9, color=WHITE)
    hint.fill       = _fill(NAVY)
    hint.alignment  = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("B2:H2")

    return _spacer(ws, 3)   # row 3 spacer → returns 4


def _write_general_info(ws, wb, row: int, config) -> int:
    """Section 1: GENERAL PROJECT INFO."""
    row = _section(ws, row, "1.  GENERAL PROJECT INFO")

    _input_row(ws, row, "Project Name",    config.project_name,    note="Appears on Cover tab and Dashboard")
    _define_name(wb, "cfg_project_name", ws.title, row)
    row += 1

    _input_row(ws, row, "Project Address", config.project_address)
    row += 1

    _input_row(ws, row, "City",            config.city)
    row += 1

    _input_row(ws, row, "State",           config.state,           units="2-letter",
               note="e.g. TX, CA, NY, FL")
    _define_name(wb, "cfg_state", ws.title, row)
    row += 1

    _input_row(ws, row, "Asset Type",      config.asset_type,
               note="condo | btr | mixed_use | townhome")
    _define_name(wb, "cfg_asset_type", ws.title, row)
    row += 1

    _input_row(ws, row, "Number of Phases", config.num_phases,     units="1\u20134",
               fmt=INTEGER_FORMAT)
    _define_name(wb, "cfg_num_phases", ws.title, row)
    row += 1

    _input_row(ws, row, "Display Units",   config.display_units,
               note="thousands | millions")
    row += 1

    cell = ws.cell(row=row, column=COL_VALUE, value=config.model_start_date)
    style_input(cell, DATE_FORMAT)
    _label(ws, row, "Model Start Date")
    _units(ws, row, "MM/DD/YYYY")
    _define_name(wb, "cfg_model_start_date", ws.title, row)
    row += 1

    _input_row(ws, row, "User Role",       config.user_role,
               note="developer | lender | mezz | lp | underwriter")
    row += 1

    return _spacer(ws, row)


def _write_region_tax(ws, wb, row: int, config) -> int:
    """Section 2: REGION & TAX SETTINGS (Phase 1 defaults)."""
    phase = config.phases[0]
    costs = phase.costs

    row = _section(ws, row, "2.  REGION & TAX SETTINGS  (Phase 1 \u2014 edit per-phase in Section 7)")

    _input_row(ws, row, "Transfer Tax",           costs.transfer_tax_pct,
               units="%", fmt=PERCENTAGE,
               note="State/county tax on sales proceeds")
    row += 1

    _input_row(ws, row, "Builder Warranty / Unit", costs.builder_warranty_per_unit,
               units="$/unit", fmt=CURRENCY_THOUSANDS,
               note="Post-construction warranty reserve")
    row += 1

    _input_row(ws, row, "Impact Fees / Unit",      costs.impact_fees_per_unit,
               units="$/unit", fmt=CURRENCY_THOUSANDS,
               note="Municipal development / impact fees")
    row += 1

    _input_row(ws, row, "Sales Commission",        costs.sales_commission_pct,
               units="%", fmt=PERCENTAGE,
               note="Broker commission on gross revenue")
    row += 1

    _input_row(ws, row, "Property Tax (Annual)",   costs.property_tax_annual,
               units="$", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Builder\u2019s Risk Insurance (Annual)", costs.insurance_annual,
               units="$", fmt=CURRENCY_THOUSANDS)
    row += 1

    return _spacer(ws, row)


def _write_phase_config(ws, wb, row: int, config) -> int:
    """Section 3: PHASE CONFIGURATION."""
    row = _section(ws, row, "3.  PHASE CONFIGURATION")

    _input_row(ws, row, "Number of Phases",  config.num_phases,
               units="1\u20134", fmt=INTEGER_FORMAT)
    row += 1

    for phase in config.phases:
        _input_row(ws, row, f"  Phase {phase.phase_num} Name", phase.phase_name)
        row += 1

    return _spacer(ws, row)


# ── Per-phase unit mix ────────────────────────────────────────────────────────

def _write_unit_mix(ws, wb, row: int, phase, config) -> int:
    """Section 4: UNIT MIX — one block per phase."""
    pn  = phase.phase_num
    pfx = f"p{pn}"

    row = _section(ws, row, f"4.  UNIT MIX \u2014 {phase.phase_name.upper()}")

    # Column header row
    ws.row_dimensions[row].height = 18
    for col, hdr in enumerate(["Unit Type", "Count", "Avg SF", "$/SF", "Price Appr."],
                               start=COL_UNITS):
        cell = ws.cell(row=row, column=col, value=hdr)
        cell.font      = _font(10, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    row += 1

    for i, unit in enumerate(phase.unit_mix):
        ws.row_dimensions[row].height = 15

        # Unit label (e.g. "Unit 1", or type name)
        lbl = ws.cell(row=row, column=COL_LABEL,
                      value=f"  Unit {i+1}  ({unit.custom_name or unit.type})")
        lbl.font = _font(10)

        # Type
        c_type = ws.cell(row=row, column=COL_UNITS, value=unit.type)
        style_input(c_type)

        # Count
        c_count = ws.cell(row=row, column=COL_VALUE, value=unit.count)
        style_input(c_count, INTEGER_FORMAT)

        # Avg SF
        c_sf = ws.cell(row=row, column=COL_TBL2, value=unit.avg_sf)
        style_input(c_sf, SF_FORMAT)

        # Price per SF (condo/townhome) or rent/mo (BTR)
        if config.asset_type in ("condo", "townhome", "mixed_use"):
            c_price = ws.cell(row=row, column=COL_TBL3, value=unit.base_price_per_sf)
            style_input(c_price, CURRENCY_THOUSANDS)
            _note(ws, row, "$/SF", COL_TBL3 + 1)
        else:
            c_price = ws.cell(row=row, column=COL_TBL3, value=unit.base_rent_per_mo)
            style_input(c_price, CURRENCY_THOUSANDS)
            _note(ws, row, "$/mo rent", COL_TBL3 + 1)

        # Price appreciation
        c_appr = ws.cell(row=row, column=COL_TBL4, value=unit.price_appreciation)
        style_input(c_appr, PERCENTAGE)

        row += 1

    # Total units row
    ws.row_dimensions[row].height = 15
    total_lbl        = ws.cell(row=row, column=COL_LABEL, value="  Total Units")
    total_lbl.font   = _font(10, bold=True)
    total_lbl.border = __import__("excel_engine.formatting.styles",
                                   fromlist=["_thick_top_border"])._thick_top_border()

    total_cell = ws.cell(row=row, column=COL_VALUE,
                          value=sum(u.count for u in phase.unit_mix))
    style_formula(total_cell, INTEGER_FORMAT)

    _define_name(wb, f"{pfx}_total_units", ws.title, row)
    row += 1

    return _spacer(ws, row)


# ── Per-phase deposit structure ───────────────────────────────────────────────

def _write_deposits(ws, wb, row: int, phase, config) -> int:
    """Section 5: DEPOSIT STRUCTURE — one block per phase."""
    if config.asset_type not in ("condo", "townhome", "mixed_use"):
        return row   # BTR has no deposit structure

    row = _section(ws, row, f"5.  DEPOSIT STRUCTURE \u2014 {phase.phase_name.upper()}")

    # Column headers
    ws.row_dimensions[row].height = 18
    for col, hdr in enumerate(["Deposit #", "% of Price", "Months After Sale"],
                               start=COL_UNITS):
        cell = ws.cell(row=row, column=col, value=hdr)
        cell.font      = _font(10, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    row += 1

    for dep in phase.deposit_structure:
        ws.row_dimensions[row].height = 15
        lbl = ws.cell(row=row, column=COL_LABEL, value=f"  Deposit {dep.deposit_num}")
        lbl.font = _font(10)

        c_num = ws.cell(row=row, column=COL_UNITS, value=dep.deposit_num)
        style_input(c_num, INTEGER_FORMAT)

        c_pct = ws.cell(row=row, column=COL_VALUE, value=dep.pct_of_price)
        style_input(c_pct, PERCENTAGE)

        c_mo = ws.cell(row=row, column=COL_TBL2, value=dep.months_after_sale)
        style_input(c_mo, INTEGER_FORMAT)

        row += 1

    # Total deposit %
    ws.row_dimensions[row].height = 15
    tot_lbl = ws.cell(row=row, column=COL_LABEL, value="  Total Deposit Coverage")
    tot_lbl.font   = _font(10, bold=True)
    from excel_engine.formatting.styles import _thick_top_border
    tot_lbl.border = _thick_top_border()

    tot_val = ws.cell(row=row, column=COL_VALUE,
                       value=sum(d.pct_of_price for d in phase.deposit_structure))
    style_formula(tot_val, PERCENTAGE)
    row += 1

    return _spacer(ws, row)


# ── Per-phase timing ──────────────────────────────────────────────────────────

def _write_timing(ws, wb, row: int, phase, config) -> int:
    """Section 6: TIMING — one block per phase."""
    t   = phase.timing
    pn  = phase.phase_num
    pfx = f"p{pn}"

    row = _section(ws, row, f"6.  TIMING \u2014 {phase.phase_name.upper()}")

    c = ws.cell(row=row, column=COL_VALUE, value=t.land_close_date)
    style_input(c, DATE_FORMAT)
    _label(ws, row, "Land Close Date")
    _units(ws, row, "MM/DD/YYYY")
    _define_name(wb, f"{pfx}_land_close_date", ws.title, row)
    row += 1

    c = ws.cell(row=row, column=COL_VALUE, value=t.sales_start_date)
    style_input(c, DATE_FORMAT)
    _label(ws, row, "Sales Start Date")
    _units(ws, row, "MM/DD/YYYY")
    _define_name(wb, f"{pfx}_sales_start_date", ws.title, row)
    row += 1

    _input_row(ws, row, "Pre-Sale % Required", t.presale_pct_required,
               units="%", fmt=PERCENTAGE,
               note="Min % sold before construction starts (0.70 = 70%)")
    _define_name(wb, f"{pfx}_presale_pct", ws.title, row)
    row += 1

    _input_row(ws, row, "Construction Duration", t.construction_duration_mo,
               units="months", fmt=INTEGER_FORMAT)
    _define_name(wb, f"{pfx}_const_duration", ws.title, row)
    row += 1

    _input_row(ws, row, "Gap to Closing", t.gap_to_closing_mo,
               units="months", fmt=INTEGER_FORMAT,
               note="Months from construction end to final unit closings")
    row += 1

    _input_row(ws, row, "Draw Curve Type", t.draw_curve_type,
               note="s_curve | linear | front_loaded | back_loaded | manual")
    row += 1

    if config.asset_type == "btr":
        _input_row(ws, row, "Months to Stabilization", t.months_to_stabilization,
                   units="months", fmt=INTEGER_FORMAT)
        row += 1
        _input_row(ws, row, "Hold Period", t.hold_period_years,
                   units="years", fmt=MULTIPLE_FORMAT,
                   note="Years held before BTR exit sale")
        row += 1

    return _spacer(ws, row)


# ── Per-phase costs ───────────────────────────────────────────────────────────

def _write_costs(ws, wb, row: int, phase, config) -> int:
    """Section 7: COSTS — one block per phase."""
    c   = phase.costs
    pn  = phase.phase_num
    pfx = f"p{pn}"

    row = _section(ws, row, f"7.  COSTS \u2014 {phase.phase_name.upper()}")

    _input_row(ws, row, "Land Cost", c.land_cost,
               units="$", fmt=CURRENCY_THOUSANDS)
    _define_name(wb, f"{pfx}_land_cost", ws.title, row)
    row += 1

    _input_row(ws, row, "Hard Cost / SF", c.hard_cost_per_sf,
               units="$/SF GFA", fmt=CURRENCY_THOUSANDS,
               note="Construction cost per gross floor area SF")
    _define_name(wb, f"{pfx}_hard_cost_per_sf", ws.title, row)
    row += 1

    _input_row(ws, row, "Contingency", c.hard_cost_contingency_pct,
               units="% hard", fmt=PERCENTAGE,
               note="Buffer on hard costs (5% typical)")
    row += 1

    _input_row(ws, row, "Soft Costs", c.soft_cost_pct,
               units="% hard", fmt=PERCENTAGE,
               note="Architecture, engineering, permits, legal")
    _define_name(wb, f"{pfx}_soft_cost_pct", ws.title, row)
    row += 1

    _input_row(ws, row, "Developer Fee", c.developer_fee_pct,
               units="% total", fmt=PERCENTAGE,
               note="Sponsor fee as % of total project cost")
    _define_name(wb, f"{pfx}_dev_fee_pct", ws.title, row)
    row += 1

    _input_row(ws, row, "Sales Commission", c.sales_commission_pct,
               units="% revenue", fmt=PERCENTAGE)
    _define_name(wb, f"{pfx}_sales_commission", ws.title, row)
    row += 1

    _input_row(ws, row, "Marketing Budget", c.marketing_total,
               units="$", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Closing Costs", c.closing_costs_pct,
               units="% revenue", fmt=PERCENTAGE,
               note="Buyer-side closing costs")
    row += 1

    _input_row(ws, row, "Builder Warranty / Unit", c.builder_warranty_per_unit,
               units="$/unit", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Impact Fees / Unit", c.impact_fees_per_unit,
               units="$/unit", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Transfer Tax", c.transfer_tax_pct,
               units="%", fmt=PERCENTAGE,
               note="0.0% TX | ~0.4% CA | 1.4% NY")
    row += 1

    _input_row(ws, row, "Property Tax (Annual)", c.property_tax_annual,
               units="$", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Builder\u2019s Risk Insurance (Annual)", c.insurance_annual,
               units="$", fmt=CURRENCY_THOUSANDS)
    row += 1

    _input_row(ws, row, "Inflation Rate", c.inflation_rate,
               units="%/yr", fmt=PERCENTAGE,
               note="Applied to hard costs over construction period")
    _define_name(wb, f"{pfx}_inflation_rate", ws.title, row)
    row += 1

    _input_row(ws, row, "Efficiency Ratio (Net/Gross)", c.efficiency_ratio,
               units="%", fmt=PERCENTAGE,
               note="Net sellable SF \u00f7 gross floor area")
    _define_name(wb, f"{pfx}_efficiency_ratio", ws.title, row)
    row += 1

    if config.asset_type == "btr":
        _input_row(ws, row, "FF&E / Unit", c.ffe_per_unit,
                   units="$/unit", fmt=CURRENCY_THOUSANDS)
        row += 1
        _input_row(ws, row, "OpEx Ratio", c.opex_ratio,
                   units="% EGI", fmt=PERCENTAGE)
        row += 1
        _input_row(ws, row, "Exit Cap Rate", c.exit_cap_rate,
                   units="%", fmt=PERCENTAGE)
        _define_name(wb, f"{pfx}_exit_cap_rate", ws.title, row)
        row += 1
        _input_row(ws, row, "Disposition Cost", c.disposition_cost_pct,
                   units="% proceeds", fmt=PERCENTAGE)
        row += 1

    return _spacer(ws, row)


# ── Per-phase financing ───────────────────────────────────────────────────────

def _write_financing(ws, wb, row: int, phase, config) -> int:
    """Section 8: FINANCING — one block per phase."""
    fin = phase.financing
    pn  = phase.phase_num
    pfx = f"p{pn}"

    row = _section(ws, row, f"8.  FINANCING \u2014 {phase.phase_name.upper()}")

    # ── Land Loan ─────────────────────────────────────────────────────────────
    _sub_header(ws, row, "Land Loan")
    row += 1

    _input_row(ws, row, "  Enabled", "Yes" if fin.land_loan.enabled else "No",
               note="Toggle off to pay cash for land")
    row += 1
    _input_row(ws, row, "  LTV", fin.land_loan.ltv,
               units="%", fmt=PERCENTAGE)
    _define_name(wb, f"{pfx}_land_ltv", ws.title, row)
    row += 1
    _input_row(ws, row, "  Annual Rate", fin.land_loan.rate,
               units="%/yr", fmt=IRR_FORMAT)
    _define_name(wb, f"{pfx}_land_rate", ws.title, row)
    row += 1
    _input_row(ws, row, "  Term", fin.land_loan.term_mo,
               units="months", fmt=INTEGER_FORMAT)
    row += 1
    _input_row(ws, row, "  Origination Fee", fin.land_loan.origination_fee_pct,
               units="%", fmt=PERCENTAGE)
    row += 1
    _input_row(ws, row, "  Repaid At", fin.land_loan.repaid_at,
               note="first_construction_draw | construction_start")
    row += 1

    # ── Construction Loan ─────────────────────────────────────────────────────
    _sub_header(ws, row, "Construction Loan")
    row += 1

    _input_row(ws, row, "  Enabled", "Yes" if fin.construction_loan.enabled else "No")
    row += 1
    _input_row(ws, row, "  LTC", fin.construction_loan.ltc,
               units="%", fmt=PERCENTAGE,
               note="Max loan as % of total project cost ex-land")
    _define_name(wb, f"{pfx}_const_ltc", ws.title, row)
    row += 1
    _input_row(ws, row, "  Rate Type", fin.construction_loan.rate_type,
               note="fixed | floating (SOFR + spread)")
    row += 1
    _input_row(ws, row, "  Annual Rate / Spread", fin.construction_loan.rate,
               units="%/yr", fmt=IRR_FORMAT)
    _define_name(wb, f"{pfx}_const_rate", ws.title, row)
    row += 1
    _input_row(ws, row, "  SOFR Rate (floating only)", fin.construction_loan.sofr_rate,
               units="%", fmt=IRR_FORMAT)
    row += 1
    _input_row(ws, row, "  Interest Reserve", fin.construction_loan.interest_reserve_type,
               note="prefunded | capitalized")
    row += 1
    _input_row(ws, row, "  Origination Fee", fin.construction_loan.origination_fee_pct,
               units="%", fmt=PERCENTAGE)
    row += 1
    if fin.construction_loan.extension_option_mo > 0:
        _input_row(ws, row, "  Extension Option", fin.construction_loan.extension_option_mo,
                   units="months", fmt=INTEGER_FORMAT)
        row += 1

    # ── Mezzanine / Preferred Equity ──────────────────────────────────────────
    _sub_header(ws, row, "Mezzanine / Preferred Equity")
    row += 1

    _input_row(ws, row, "  Enabled", "Yes" if fin.mezz.enabled else "No",
               note="Toggle on to activate mezz layer")
    row += 1
    _input_row(ws, row, "  Structure", fin.mezz.structure,
               note="mezz_debt | preferred_equity")
    row += 1
    _input_row(ws, row, "  Commitment", fin.mezz.amount,
               units="$", fmt=CURRENCY_THOUSANDS)
    _define_name(wb, f"{pfx}_mezz_amount", ws.title, row)
    row += 1
    _input_row(ws, row, "  Rate", fin.mezz.rate,
               units="%/yr", fmt=IRR_FORMAT)
    _define_name(wb, f"{pfx}_mezz_rate", ws.title, row)
    row += 1
    _input_row(ws, row, "  Payment Type", fin.mezz.payment_type,
               note="cash_pay | pik | hybrid")
    row += 1
    _input_row(ws, row, "  Origination Fee", fin.mezz.origination_fee_pct,
               units="%", fmt=PERCENTAGE)
    row += 1

    # ── Permanent Loan (BTR only) ─────────────────────────────────────────────
    if config.asset_type == "btr":
        _sub_header(ws, row, "Permanent Loan (BTR)")
        row += 1
        _input_row(ws, row, "  Enabled", "Yes" if fin.permanent_loan.enabled else "No")
        row += 1
        _input_row(ws, row, "  LTV", fin.permanent_loan.ltv,
                   units="%", fmt=PERCENTAGE)
        row += 1
        _input_row(ws, row, "  Rate", fin.permanent_loan.rate,
                   units="%/yr", fmt=IRR_FORMAT)
        row += 1
        _input_row(ws, row, "  Amortization", fin.permanent_loan.amort_years,
                   units="years", fmt=INTEGER_FORMAT,
                   note="0 = interest only")
        row += 1
        _input_row(ws, row, "  Origination Fee", fin.permanent_loan.origination_fee_pct,
                   units="%", fmt=PERCENTAGE)
        row += 1

    return _spacer(ws, row)


# ── Waterfall ─────────────────────────────────────────────────────────────────

def _write_waterfall(ws, wb, row: int, config) -> int:
    """Section 9: WATERFALL."""
    wf = config.waterfall

    row = _section(ws, row, "9.  WATERFALL")

    _input_row(ws, row, "LP Equity %", wf.lp_equity_pct,
               units="%", fmt=PERCENTAGE,
               note="LP\u2019s share of total equity (LP + GP must = 100%)")
    _define_name(wb, "wf_lp_pct", ws.title, row)
    row += 1

    _input_row(ws, row, "GP Equity %", wf.gp_equity_pct,
               units="%", fmt=PERCENTAGE)
    _define_name(wb, "wf_gp_pct", ws.title, row)
    row += 1

    _input_row(ws, row, "Return of Capital First",
               "Yes" if wf.return_of_capital_first else "No",
               note="LP and GP recover invested capital before profit split")
    row += 1

    _input_row(ws, row, "Preferred Return Rate", wf.preferred_return_rate,
               units="%/yr", fmt=PERCENTAGE)
    _define_name(wb, "wf_pref_rate", ws.title, row)
    row += 1

    _input_row(ws, row, "Pref Compounding", wf.preferred_return_compounding,
               note="annual | monthly")
    row += 1

    _input_row(ws, row, "GP Catch-Up Enabled",
               "Yes" if wf.gp_catchup_enabled else "No")
    row += 1

    _input_row(ws, row, "GP Catch-Up %", wf.gp_catchup_pct,
               units="%", fmt=PERCENTAGE,
               note="GP\u2019s share during catch-up phase (50% typical)")
    row += 1

    # ── Hurdle tiers ──────────────────────────────────────────────────────────
    for i, tier in enumerate(wf.tiers):
        _sub_header(ws, row, f"Tier {i+1}")
        row += 1

        irr_val = tier.irr_hurdle if tier.irr_hurdle is not None else "None"
        em_val  = tier.em_hurdle  if tier.em_hurdle  is not None else "None"

        _input_row(ws, row, f"  IRR Hurdle", irr_val,
                   units="%" if isinstance(irr_val, float) else "",
                   fmt=PERCENTAGE if isinstance(irr_val, float) else None,
                   note="None = residual catch-all tier")
        row += 1
        _input_row(ws, row, f"  EM Hurdle", em_val,
                   units="x" if isinstance(em_val, float) else "",
                   fmt=MULTIPLE_FORMAT if isinstance(em_val, float) else None)
        row += 1
        _input_row(ws, row, f"  LP Split", tier.lp_split,
                   units="%", fmt=PERCENTAGE)
        row += 1
        _input_row(ws, row, f"  GP Split", tier.gp_split,
                   units="%", fmt=PERCENTAGE)
        row += 1

    return _spacer(ws, row)


# ── Sensitivity ───────────────────────────────────────────────────────────────

def _write_sensitivity(ws, wb, row: int, config) -> int:
    """Section 10: SENSITIVITY."""
    s = config.sensitivity

    row = _section(ws, row, "10. SENSITIVITY ANALYSIS")

    _input_row(ws, row, "Output Metric", s.output_metric,
               note="levered_irr | unlevered_irr | equity_multiple | net_profit | profit_margin")
    row += 1

    # X variable + 5-value range across D-H
    _input_row(ws, row, "X-Axis Variable", s.x_variable,
               note="price_per_sf | construction_cost_per_sf | exit_cap_rate | ...")
    row += 1

    _label(ws, row, "  X Range (5 values)")
    _note(ws, row, "base case in centre (position 3)")
    for i, val in enumerate(s.x_range):
        c = ws.cell(row=row, column=COL_VALUE + i, value=val)
        style_input(c)
    ws.row_dimensions[row].height = 15
    row += 1

    # Y variable + 5-value range
    _input_row(ws, row, "Y-Axis Variable", s.y_variable,
               note="price_per_sf | construction_cost_per_sf | exit_cap_rate | ...")
    row += 1

    _label(ws, row, "  Y Range (5 values)")
    _note(ws, row, "base case in centre (position 3)")
    for i, val in enumerate(s.y_range):
        c = ws.cell(row=row, column=COL_VALUE + i, value=val)
        style_input(c)
    ws.row_dimensions[row].height = 15
    row += 1

    return _spacer(ws, row)


# ── Color legend ──────────────────────────────────────────────────────────────

def _write_color_legend(ws, wb, row: int) -> int:
    """Section 11: CELL COLOR LEGEND (compact version)."""
    row = _section(ws, row, "11. CELL COLOR LEGEND")

    legend_items = [
        (BLUE_INPUT,  None,        False, "Blue text \u2014 hardcoded user input (change freely)"),
        ("000000",    None,        False, "Black text \u2014 formula / calculated value (do not edit)"),
        (GREEN_LINK,  None,        False, "Green text \u2014 cross-sheet formula link (do not edit)"),
        (RED_WARNING, None,        True,  "Red bold text \u2014 warning or error requiring attention"),
        (BLUE_INPUT,  YELLOW_FILL, False, "Yellow fill \u2014 key assumption requiring review"),
    ]

    for font_color, fill_color, bold, desc in legend_items:
        ws.row_dimensions[row].height = 16

        sample           = ws.cell(row=row, column=COL_LABEL, value="Sample")
        sample.font      = _font(10, bold=bold, color=font_color)
        sample.fill      = _fill(fill_color) if fill_color else _fill("FFFFFF")
        sample.alignment = Alignment(horizontal="center", vertical="center")

        desc_cell           = ws.cell(row=row, column=COL_UNITS, value=desc)
        desc_cell.font      = _font(10)
        desc_cell.alignment = Alignment(horizontal="left", vertical="center")
        row += 1

    return _spacer(ws, row)


# ── Sub-header helper (bold label, thin bottom line, no navy) ─────────────────

def _sub_header(ws, row: int, text: str) -> None:
    """Bold black sub-header for loan type groups within financing section."""
    ws.row_dimensions[row].height = 18
    cell           = ws.cell(row=row, column=COL_LABEL, value=text)
    cell.font      = _font(10, bold=True)
    cell.alignment = Alignment(horizontal="left", vertical="center")
    from excel_engine.formatting.styles import _thin_bottom_border
    cell.border    = _thin_bottom_border()


# ──────────────────────────────────────────────────────────────────────────────
# Public function
# ──────────────────────────────────────────────────────────────────────────────

def build_config_tab(wb, config: "ProjectConfig") -> None:
    """
    Create (or overwrite) the Config worksheet in wb.
    All user-input values from config are written as blue input_cell styled cells.
    Key cells receive named ranges for cross-sheet referencing.
    """
    # ── Create / select worksheet ─────────────────────────────────────────────
    if "Config" in wb.sheetnames:
        del wb["Config"]

    # Insert after Cover (index 1) if Cover exists, else at end
    insert_idx = 1 if "Cover" in wb.sheetnames else len(wb.sheetnames)
    ws = wb.create_sheet("Config", insert_idx)

    ws.sheet_properties.tabColor = NAVY
    ws.sheet_view.showGridLines  = False

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 32
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 14
    ws.column_dimensions["F"].width = 14
    ws.column_dimensions["G"].width = 14
    ws.column_dimensions["H"].width = 14

    # ── Build sections ────────────────────────────────────────────────────────
    row = _write_tab_header(ws, 1)                         # rows 1-3
    row = _write_general_info(ws, wb, row, config)         # section 1
    row = _write_region_tax(ws, wb, row, config)           # section 2
    row = _write_phase_config(ws, wb, row, config)         # section 3

    for phase in config.phases:                             # sections 4-8 per phase
        row = _write_unit_mix(ws, wb, row, phase, config)
        row = _write_deposits(ws, wb, row, phase, config)
        row = _write_timing(ws, wb, row, phase, config)
        row = _write_costs(ws, wb, row, phase, config)
        row = _write_financing(ws, wb, row, phase, config)

    row = _write_waterfall(ws, wb, row, config)            # section 9
    row = _write_sensitivity(ws, wb, row, config)          # section 10
    row = _write_color_legend(ws, wb, row)                 # section 11

    # ── Freeze rows 1-3 + col A ───────────────────────────────────────────────
    ws.freeze_panes = "B4"

    # ── Print setup ───────────────────────────────────────────────────────────
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToPage   = True
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToHeight = 0


# ──────────────────────────────────────────────────────────────────────────────
# Self-test
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..")))

    from openpyxl import Workbook

    from api.schemas.project import ProjectConfig
    from excel_engine.formatting.styles import register_styles
    from excel_engine.tabs.tab_cover import build_cover_tab

    config = ProjectConfig()
    wb     = Workbook()
    register_styles(wb)

    build_cover_tab(wb, config)
    build_config_tab(wb, config)

    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    path = os.path.join(os.path.dirname(__file__), "..", "..", "test_config.xlsx")
    wb.save(path)
    print(f"Saved: {path}")
    print(f"Sheets: {wb.sheetnames}")

    ws = wb["Config"]

    # ── Assertions ────────────────────────────────────────────────────────────
    # Named ranges
    assert "cfg_project_name"    in wb.defined_names, "Missing cfg_project_name"
    assert "cfg_state"           in wb.defined_names, "Missing cfg_state"
    assert "cfg_num_phases"      in wb.defined_names, "Missing cfg_num_phases"
    assert "p1_land_cost"        in wb.defined_names, "Missing p1_land_cost"
    assert "p1_const_rate"       in wb.defined_names, "Missing p1_const_rate"
    assert "p1_const_ltc"        in wb.defined_names, "Missing p1_const_ltc"
    assert "wf_lp_pct"           in wb.defined_names, "Missing wf_lp_pct"
    assert "wf_pref_rate"        in wb.defined_names, "Missing wf_pref_rate"
    print(f"Named ranges OK: {sorted(wb.defined_names)}")

    # Find and verify a few key values by scanning for them
    def find_value(ws, value):
        for r in ws.iter_rows():
            for c in r:
                if c.value == value:
                    return c
        return None

    assert find_value(ws, "New Condo Development") is not None, "project_name not found"
    assert find_value(ws, "Austin")                is not None, "city not found"
    assert find_value(ws, "TX")                    is not None, "state not found"
    assert find_value(ws, 0.085)                   is not None, "const_rate 8.5% not found"
    assert find_value(ws, 8_000_000.0)             is not None, "land_cost $8M not found"
    assert find_value(ws, 0.90)                    is not None, "LP 90% not found"
    assert find_value(ws, 0.08)                    is not None, "pref_rate 8% not found"
    print("Value spot-checks: PASS")

    # Blue text on input cells (D column = COL_VALUE = 4)
    def get_d_cells(ws):
        return [ws.cell(row=r, column=4) for r in range(1, ws.max_row + 1)
                if ws.cell(row=r, column=4).value is not None]

    d_cells = get_d_cells(ws)
    blue_count = sum(1 for c in d_cells
                     if c.font and c.font.color and
                     c.font.color.type == "rgb" and
                     c.font.color.rgb[-6:].upper() == "0000FF")
    print(f"Blue input cells in col D: {blue_count} / {len(d_cells)} value cells")
    assert blue_count > 20, f"Expected >20 blue input cells, got {blue_count}"
    print("Input cell color check: PASS")

    # Tab color
    assert ws.sheet_properties.tabColor.value.upper()[-6:] == NAVY.upper(), "Tab color not navy"
    print("Tab color: PASS")

    print(f"\nConfig tab: {ws.max_row} rows, {ws.max_column} columns")
    print("ALL ASSERTIONS PASSED")
