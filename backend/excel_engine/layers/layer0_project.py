"""
excel_engine.layers.layer0_project
===================================
Layer 0: Unlevered project cash flows (asset level, no financing).

This is the base truth of the model. All other layers sit above this one.

Public function:
    calculate_layer0(phase_config, model_start_date, total_months) -> dict

Returns a dict of monthly arrays (each list[float], length = total_months):
    revenue_gross          -- total gross revenue from unit sales
    revenue_deposits       -- deposit receipts by collection date
    revenue_final_closing  -- final closing proceeds (price minus prior deposits)
    cost_land              -- land acquisition cost (single month at close)
    cost_hard              -- hard construction costs (draw curve)
    cost_contingency       -- contingency on hard costs
    cost_soft              -- soft costs (60% pre-construction, 40% during)
    cost_dev_fee           -- developer fee (pro-rata over construction)
    cost_commissions       -- sales commissions (at closing)
    cost_marketing         -- marketing spend (spread over sales period)
    cost_warranty          -- builder warranty per unit (at closing)
    cost_impact_fees       -- impact fees per unit (at closing)
    cost_transfer_tax      -- transfer tax (at closing)
    cost_property_tax      -- property tax (monthly during construction)
    cost_insurance         -- insurance (monthly during construction)
    ufcf                   -- unlevered free cash flow (revenue minus all costs)

Plus scalar summaries:
    total_gross_revenue, total_costs, net_profit
    land_close_idx, sales_start_idx, pre_sale_months,
    construction_start_idx, construction_end_idx, final_closing_idx,
    total_gfa, hard_costs_base, total_soft_cost, total_dev_fee_amount

Key assumptions:
    - Sales absorption: linear from sales_start until presale trigger is met,
      then remaining units sold over the construction period
    - Deposits collected per deposit_structure timing (months_after_sale offset),
      capped at final_closing_idx
    - Final closing proceeds = unit price - deposits already received,
      paid at final_closing_idx
    - Hard costs follow the configured draw curve over construction period
    - Hard costs inflated monthly: draw_pct * hard_costs_base * (1+rate)^(month/12)
    - Soft costs: 60% pre-construction (land_close -> construction_start),
      40% during construction
    - Developer fee base: land + hard*(1+contingency) + soft (excludes dev fee)
    - Commissions, warranty, impact fees, transfer tax: all at final_closing_idx
    - Marketing: spread evenly over full sales absorption period
    - Property tax + insurance: monthly during construction only
"""

from __future__ import annotations

import math
import os
import sys
from datetime import date
from typing import TYPE_CHECKING

# Ensure backend/ is on sys.path so absolute imports work when this file is
# run directly (python layer0_project.py) — harmless when imported as a package.
_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from excel_engine.utils.date_utils import month_index  # noqa: E402
from excel_engine.utils.draw_curves import get_draw_curve  # noqa: E402

if TYPE_CHECKING:
    from api.schemas.project import Phase


# ──────────────────────────────────────────────────────────────────────────────
# Public function
# ──────────────────────────────────────────────────────────────────────────────

def calculate_layer0(
    phase_config: "Phase",
    model_start_date: date,
    total_months: int,
) -> dict:
    """
    Compute all Layer 0 (unlevered) monthly cash flows for a single phase.

    Parameters
    ----------
    phase_config     : Phase  — the full phase configuration object
    model_start_date : date   — month index 0 (first column of the model)
    total_months     : int    — number of monthly columns to generate

    Returns
    -------
    dict with 16 list[float] arrays (length = total_months) and scalar summaries.
    All monetary values in full dollars. All arrays are zero-padded for months
    outside each item's activity window.
    """
    t        = phase_config.timing
    c        = phase_config.costs
    units    = phase_config.unit_mix
    deposits = phase_config.deposit_structure

    # ── Initialise all arrays ─────────────────────────────────────────────────
    revenue_gross         = [0.0] * total_months
    revenue_deposits      = [0.0] * total_months
    revenue_final_closing = [0.0] * total_months
    cost_land             = [0.0] * total_months
    cost_hard             = [0.0] * total_months
    cost_contingency      = [0.0] * total_months
    cost_soft             = [0.0] * total_months
    cost_dev_fee          = [0.0] * total_months
    cost_commissions      = [0.0] * total_months
    cost_marketing        = [0.0] * total_months
    cost_warranty         = [0.0] * total_months
    cost_impact_fees      = [0.0] * total_months
    cost_transfer_tax     = [0.0] * total_months
    cost_property_tax     = [0.0] * total_months
    cost_insurance        = [0.0] * total_months

    # ── Timeline indices ──────────────────────────────────────────────────────
    land_close_idx  = month_index(t.land_close_date,  model_start_date)
    sales_start_idx = month_index(t.sales_start_date, model_start_date)
    presale_pct = t.presale_pct_required
    dur         = t.construction_duration_mo

    if presale_pct <= 0.0:
        pre_sale_months = 0
    elif presale_pct >= 1.0:
        pre_sale_months = dur
    else:
        pre_sale_months = math.ceil(presale_pct / (1.0 - presale_pct) * dur)

    construction_start_idx = sales_start_idx + pre_sale_months
    construction_end_idx   = construction_start_idx + dur
    final_closing_idx      = min(
        construction_end_idx + t.gap_to_closing_mo,
        total_months - 1,
    )

    # ── Derived cost quantities ───────────────────────────────────────────────
    total_units     = sum(u.count for u in units)
    total_gfa       = sum(u.count * u.avg_sf for u in units) / c.efficiency_ratio
    hard_costs_base = total_gfa * c.hard_cost_per_sf
    total_soft_cost = hard_costs_base * c.soft_cost_pct
    total_dep_pct   = sum(d.pct_of_price for d in deposits)

    # ── Land cost ─────────────────────────────────────────────────────────────
    if 0 <= land_close_idx < total_months:
        cost_land[land_close_idx] = c.land_cost

    # ── Hard costs with monthly inflation ────────────────────────────────────
    # draw_pcts: fractional percentages summing to ~1.0
    draw_pcts = get_draw_curve(
        t.draw_curve_type,
        1.0,
        dur,
        manual=t.draw_curve_manual,
    )
    for i, pct in enumerate(draw_pcts):
        inflation = (1.0 + c.inflation_rate) ** (i / 12.0)
        ti = construction_start_idx + i
        if 0 <= ti < total_months:
            cost_hard[ti]        = pct * hard_costs_base * inflation
            cost_contingency[ti] = cost_hard[ti] * c.hard_cost_contingency_pct

    # ── Soft costs: 60% pre-construction, 40% during construction ────────────
    pre_const_months = max(0, construction_start_idx - max(0, land_close_idx))

    if pre_const_months == 0:
        # No pre-construction window: absorb the full 60% into construction
        pre_soft = 0.0
        dur_soft = total_soft_cost
    else:
        pre_soft = 0.60 * total_soft_cost
        dur_soft = 0.40 * total_soft_cost

    if pre_const_months > 0:
        mo_pre_soft = pre_soft / pre_const_months
        soft_start  = max(0, land_close_idx)
        for i in range(pre_const_months):
            ti = soft_start + i
            if 0 <= ti < total_months:
                cost_soft[ti] += mo_pre_soft

    if dur > 0:
        mo_dur_soft = dur_soft / dur
        for i in range(dur):
            ti = construction_start_idx + i
            if 0 <= ti < total_months:
                cost_soft[ti] += mo_dur_soft

    # ── Developer fee: pro-rata over construction ─────────────────────────────
    # Base = land + hard*(1+contingency) + soft — excludes dev fee itself
    base_cost_for_fee = (
        c.land_cost
        + hard_costs_base * (1.0 + c.hard_cost_contingency_pct)
        + total_soft_cost
    )
    total_dev_fee_amount = base_cost_for_fee * c.developer_fee_pct
    if dur > 0:
        mo_dev_fee = total_dev_fee_amount / dur
        for i in range(dur):
            ti = construction_start_idx + i
            if 0 <= ti < total_months:
                cost_dev_fee[ti] = mo_dev_fee

    # ── Property tax + insurance: monthly during construction ─────────────────
    mo_prop_tax  = c.property_tax_annual / 12.0
    mo_insurance = c.insurance_annual   / 12.0
    for i in range(dur):
        ti = construction_start_idx + i
        if 0 <= ti < total_months:
            cost_property_tax[ti] = mo_prop_tax
            cost_insurance[ti]    = mo_insurance

    # ── Sales absorption, revenue, and deposit collection ─────────────────────
    # Two-phase linear absorption:
    #   Phase 1 (pre-sale):    sell presale_pct  * unit.count over pre_sale_months months
    #   Phase 2 (construction): sell remaining units over construction_duration_mo months
    # Unit price at sale month t_s: base_price_per_sf * avg_sf * (1+appreciation)^(t_s/12)
    # Cash received: deposits at scheduled months (capped at final_closing_idx),
    #   plus the remaining balance at final_closing_idx.

    fc = min(final_closing_idx, total_months - 1)

    for unit in units:
        presale_units      = presale_pct * unit.count
        construction_units = unit.count  - presale_units

        mo_presale      = (presale_units      / pre_sale_months) if pre_sale_months > 0 else 0.0
        mo_construction = (construction_units / dur)             if dur > 0             else 0.0

        def _book_sale(t_s: int, units_qty: float) -> None:
            """Record revenue and deposit cash flows for units_qty sold at month t_s."""
            if units_qty <= 0 or t_s < 0 or t_s >= total_months:
                return

            price = (
                unit.base_price_per_sf
                * unit.avg_sf
                * (1.0 + unit.price_appreciation) ** (t_s / 12.0)
            )
            gross = units_qty * price
            revenue_gross[t_s] += gross

            for dep in deposits:
                coll_mo = min(t_s + dep.months_after_sale, fc)
                revenue_deposits[coll_mo] += gross * dep.pct_of_price

            revenue_final_closing[fc] += gross * (1.0 - total_dep_pct)

        # Phase 1: pre-sale absorption
        for i in range(pre_sale_months):
            _book_sale(sales_start_idx + i, mo_presale)

        # Edge case: presale_pct > 0 but pre_sale_months rounded to 0
        if pre_sale_months == 0 and presale_units > 0:
            _book_sale(construction_start_idx, presale_units)

        # Phase 2: construction-period absorption
        for i in range(dur):
            _book_sale(construction_start_idx + i, mo_construction)

    # ── Closing-date costs ────────────────────────────────────────────────────
    total_gross_revenue = sum(revenue_gross)

    cost_commissions[fc]  = total_gross_revenue * c.sales_commission_pct
    cost_warranty[fc]     = total_units          * c.builder_warranty_per_unit
    cost_impact_fees[fc]  = total_units          * c.impact_fees_per_unit
    cost_transfer_tax[fc] = total_gross_revenue  * c.transfer_tax_pct

    # ── Marketing: spread evenly over the full sales absorption period ─────────
    sales_period = max(1, construction_end_idx - sales_start_idx)
    mo_marketing = c.marketing_total / sales_period
    for i in range(sales_period):
        ti = sales_start_idx + i
        if 0 <= ti < total_months:
            cost_marketing[ti] = mo_marketing

    # ── UFCF = cash inflows - cash outflows ───────────────────────────────────
    ufcf = []
    for i in range(total_months):
        inflow  = revenue_deposits[i] + revenue_final_closing[i]
        outflow = (
            cost_land[i]         + cost_hard[i]        + cost_contingency[i]
            + cost_soft[i]       + cost_dev_fee[i]     + cost_commissions[i]
            + cost_marketing[i]  + cost_warranty[i]    + cost_impact_fees[i]
            + cost_transfer_tax[i] + cost_property_tax[i] + cost_insurance[i]
        )
        ufcf.append(inflow - outflow)

    # ── Scalar summaries ──────────────────────────────────────────────────────
    total_costs = (
        sum(cost_land)         + sum(cost_hard)         + sum(cost_contingency)
        + sum(cost_soft)       + sum(cost_dev_fee)      + sum(cost_commissions)
        + sum(cost_marketing)  + sum(cost_warranty)     + sum(cost_impact_fees)
        + sum(cost_transfer_tax) + sum(cost_property_tax) + sum(cost_insurance)
    )
    net_profit = total_gross_revenue - total_costs

    return {
        # ── Monthly cash flow arrays ──────────────────────────────────────────
        "revenue_gross":          revenue_gross,
        "revenue_deposits":       revenue_deposits,
        "revenue_final_closing":  revenue_final_closing,
        "cost_land":              cost_land,
        "cost_hard":              cost_hard,
        "cost_contingency":       cost_contingency,
        "cost_soft":              cost_soft,
        "cost_dev_fee":           cost_dev_fee,
        "cost_commissions":       cost_commissions,
        "cost_marketing":         cost_marketing,
        "cost_warranty":          cost_warranty,
        "cost_impact_fees":       cost_impact_fees,
        "cost_transfer_tax":      cost_transfer_tax,
        "cost_property_tax":      cost_property_tax,
        "cost_insurance":         cost_insurance,
        "ufcf":                   ufcf,
        # ── Scalar summaries ──────────────────────────────────────────────────
        "total_gross_revenue":    total_gross_revenue,
        "total_costs":            total_costs,
        "net_profit":             net_profit,
        # ── Timeline metadata (for higher layers) ─────────────────────────────
        "land_close_idx":         land_close_idx,
        "sales_start_idx":        sales_start_idx,
        "pre_sale_months":        pre_sale_months,
        "construction_start_idx": construction_start_idx,
        "construction_end_idx":   construction_end_idx,
        "final_closing_idx":      final_closing_idx,
        "total_gfa":              total_gfa,
        "hard_costs_base":        hard_costs_base,
        "total_soft_cost":        total_soft_cost,
        "total_dev_fee_amount":   total_dev_fee_amount,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from api.schemas.project import ProjectConfig
    from excel_engine.utils.date_utils import add_months, total_model_months
    from excel_engine.utils.irr import calculate_irr

    SEP = "=" * 60

    print(SEP)
    print("TEST: Layer 0 -- Austin Condo Template (default ProjectConfig)")
    print(SEP)

    config   = ProjectConfig()
    n_months = total_model_months(config)
    phase    = config.phases[0]
    result   = calculate_layer0(phase, config.model_start_date, n_months)

    t = phase.timing

    # ── Timeline summary ──────────────────────────────────────────────────────
    print(f"\n  model_start_date      = {config.model_start_date}")
    print(f"  land_close_idx        = {result['land_close_idx']}   "
          f"({add_months(config.model_start_date, result['land_close_idx'])})")
    print(f"  sales_start_idx       = {result['sales_start_idx']}   "
          f"({add_months(config.model_start_date, result['sales_start_idx'])})")
    print(f"  pre_sale_months       = {result['pre_sale_months']}")
    print(f"  construction_start    = {result['construction_start_idx']}  "
          f"({add_months(config.model_start_date, result['construction_start_idx'])})")
    print(f"  construction_end      = {result['construction_end_idx']}  "
          f"({add_months(config.model_start_date, result['construction_end_idx'])})")
    print(f"  final_closing         = {result['final_closing_idx']}  "
          f"({add_months(config.model_start_date, result['final_closing_idx'])})")
    print(f"  total_months          = {n_months}")

    # ── Cost build-up ─────────────────────────────────────────────────────────
    print(f"\n  total_gfa             = {result['total_gfa']:>14,.0f} SF")
    print(f"  hard_costs_base       = {result['hard_costs_base']:>14,.0f}")
    print(f"  total_soft_cost       = {result['total_soft_cost']:>14,.0f}")
    print(f"  total_dev_fee_amount  = {result['total_dev_fee_amount']:>14,.0f}")

    # ── P&L summary ───────────────────────────────────────────────────────────
    print(f"\n  Total gross revenue   = ${result['total_gross_revenue']:>14,.0f}")
    print(f"  Total costs           = ${result['total_costs']:>14,.0f}")
    print(f"  Net profit            = ${result['net_profit']:>14,.0f}")
    margin = result['net_profit'] / result['total_gross_revenue']
    print(f"  Profit margin         = {margin:.1%}")

    # ── Cost detail breakdown ─────────────────────────────────────────────────
    print(f"\n  Cost detail:")
    cost_keys = [
        ("cost_land",         "Land"),
        ("cost_hard",         "Hard costs"),
        ("cost_contingency",  "Contingency"),
        ("cost_soft",         "Soft costs"),
        ("cost_dev_fee",      "Developer fee"),
        ("cost_commissions",  "Commissions"),
        ("cost_marketing",    "Marketing"),
        ("cost_warranty",     "Warranty"),
        ("cost_impact_fees",  "Impact fees"),
        ("cost_transfer_tax", "Transfer tax"),
        ("cost_property_tax", "Property tax"),
        ("cost_insurance",    "Insurance"),
    ]
    for key, label in cost_keys:
        val = sum(result[key])
        if val > 0:
            print(f"    {label:<20}  ${val:>14,.0f}")

    # ── UFCF first and last 5 months ──────────────────────────────────────────
    ufcf = result["ufcf"]
    print(f"\n  UFCF -- first 5 months:")
    for i in range(5):
        mo_label = add_months(config.model_start_date, i)
        print(f"    Month {i:>3} ({mo_label}):  ${ufcf[i]:>14,.0f}")
    print(f"  UFCF -- last 5 months:")
    for i in range(n_months - 5, n_months):
        mo_label = add_months(config.model_start_date, i)
        print(f"    Month {i:>3} ({mo_label}):  ${ufcf[i]:>14,.0f}")

    # ── Unlevered IRR ─────────────────────────────────────────────────────────
    irr = calculate_irr(ufcf)
    if irr is not None:
        print(f"\n  Unlevered IRR (annual) = {irr:.2%}")
    else:
        print(f"\n  Unlevered IRR          = None (no sign change or non-convergent)")

    # ── Assertions ────────────────────────────────────────────────────────────
    print()

    # Revenue integrity: deposits + final_closing == gross_revenue
    cash_revenue = sum(result["revenue_deposits"]) + sum(result["revenue_final_closing"])
    assert abs(cash_revenue - result["total_gross_revenue"]) < 1.0, (
        f"Revenue mismatch: deposits+closing=${cash_revenue:,.0f} "
        f"vs gross=${result['total_gross_revenue']:,.0f}"
    )
    print("  PASS: revenue_deposits + revenue_final_closing == total_gross_revenue")

    # UFCF length
    assert len(ufcf) == n_months, \
        f"UFCF length {len(ufcf)} != total_months {n_months}"
    print("  PASS: UFCF length matches total_months")

    # Revenue and profit are positive
    assert result["total_gross_revenue"] > 0, "Gross revenue must be > 0"
    assert result["total_costs"]         > 0, "Total costs must be > 0"
    assert result["net_profit"]          > 0, "Net profit must be > 0 for Austin template"
    print("  PASS: revenue, costs, and net profit are all positive")

    # UFCF has sign changes (required for IRR to exist)
    has_neg = any(v < 0 for v in ufcf)
    has_pos = any(v > 0 for v in ufcf)
    assert has_neg and has_pos, "UFCF must contain both negative and positive values"
    print("  PASS: UFCF has sign changes (both negative and positive months)")

    # IRR exists and is a reasonable range for development projects
    assert irr is not None, "Unlevered IRR must not be None for Austin template"
    assert 0.05 < irr < 2.00, f"IRR {irr:.2%} is outside the plausible range 5%-200%"
    print(f"  PASS: Unlevered IRR = {irr:.2%} (in plausible range 5%-200%)")

    print()
    print(SEP)
    print("All Layer 0 tests passed.")
    print(SEP)
