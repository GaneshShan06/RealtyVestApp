"""
excel_engine.layers.layer2_senior_debt
=======================================
Layer 2: Senior debt cash flows (land loan + construction loan).

Public function:
    calculate_layer2(layer0, phase_config, model_start_date, total_months) -> dict

Returns monthly arrays (all length = total_months):
    land_loan_proceeds     -- loan funded at land_close_date
    land_loan_interest     -- monthly cash interest (IO: balance * rate/12)
    land_loan_repayment    -- principal repaid in full at first construction draw
    land_loan_balance      -- running balance (constant between fund and repayment)

    const_loan_draws       -- monthly draws following hard cost schedule
    const_loan_interest    -- cash interest paid this month (0 if capitalized)
    const_loan_repayment   -- repaid pro-rata from closing proceeds
    const_loan_balance     -- running balance (grows if interest is capitalized)

    total_debt_proceeds    -- land_loan_proceeds + const_loan_draws each month
    total_debt_service     -- all cash outflows to lenders:
                              land_interest + land_repayment
                              + const_interest + const_repayment
                              + origination_fees

    levered_free_cash_flow -- UFCF + total_debt_proceeds - total_debt_service
                              Identity holds exactly for every month.

Scalars:
    land_loan_amount       -- principal funded (0 if disabled)
    const_loan_commitment  -- max loan commitment (0 if disabled)
    total_interest_paid    -- land cash interest + all construction interest
                              (capitalized interest counted at closing)
    total_equity_required  -- abs(sum of negative levered_free_cash_flow)
    peak_debt_balance      -- max(const_loan_balance)

Land loan:
    - Funded at land_close_date for ltv * land_cost
    - IO: interest = loan_amount * rate/12 each month from funding to repayment
    - Repaid in full at construction_start (first draw month)
    - Origination fee paid at funding

Construction loan:
    - Commitment = ltc * (total_costs - land_cost)   [LTC excludes land]
    - Draws each month proportional to that month's hard cost as % of total hard
    - Interest = drawn_balance * rate/12  each month
      Capitalized (default): interest rolled into balance, no cash outflow
      Cash pay: interest is a cash outflow in const_loan_interest
    - Balance repaid in full at final_closing_idx
    - Origination fee paid at first draw (construction_start_idx)
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from excel_engine.utils.date_utils import month_index  # noqa: E402

if TYPE_CHECKING:
    from datetime import date
    from api.schemas.project import Phase


# ──────────────────────────────────────────────────────────────────────────────
# Public function
# ──────────────────────────────────────────────────────────────────────────────

def calculate_layer2(
    layer0: dict,
    phase_config: "Phase",
    model_start_date: "date",
    total_months: int,
) -> dict:
    """
    Overlay senior debt cash flows onto Layer 0 UFCF to produce levered FCF.

    Parameters
    ----------
    layer0          : dict   Output of calculate_layer0()
    phase_config    : Phase  Full phase configuration (timing, costs, financing)
    model_start_date: date   Month index 0 anchor date
    total_months    : int    Length of all output arrays

    Returns
    -------
    dict  Monthly arrays + scalar summaries. Identity guaranteed:
          levered_free_cash_flow[t] == UFCF[t] + debt_proceeds[t] - debt_service[t]
    """
    fin = phase_config.financing
    ll  = fin.land_loan
    cl  = fin.construction_loan
    t_  = phase_config.timing
    c_  = phase_config.costs

    ufcf      = layer0["ufcf"]
    cost_hard = layer0["cost_hard"]
    n         = total_months

    # Timeline indices
    land_close_idx         = month_index(t_.land_close_date,  model_start_date)
    construction_start_idx = layer0["construction_start_idx"]
    construction_end_idx   = layer0["construction_end_idx"]
    final_closing_idx      = layer0["final_closing_idx"]

    # ── Initialise all arrays ─────────────────────────────────────────────────
    land_proceeds    = [0.0] * n
    land_interest    = [0.0] * n
    land_repayment   = [0.0] * n
    land_balance     = [0.0] * n

    const_draws      = [0.0] * n
    const_interest   = [0.0] * n   # cash only (0 if capitalized)
    const_repayment  = [0.0] * n
    const_balance    = [0.0] * n

    orig_fees        = [0.0] * n   # included in debt_service

    # ── Land Loan ─────────────────────────────────────────────────────────────
    land_cost        = c_.land_cost
    land_loan_amount = 0.0

    if ll.enabled and land_cost > 0:
        land_loan_amount = ll.ltv * land_cost
        ll_monthly_rate  = ll.rate / 12.0
        ll_orig_fee      = land_loan_amount * ll.origination_fee_pct

        fund_idx  = max(0, land_close_idx)
        repay_idx = min(construction_start_idx, n - 1)

        # Fund the loan
        if fund_idx < n:
            land_proceeds[fund_idx] = land_loan_amount
            orig_fees[fund_idx]    += ll_orig_fee

        # IO interest: accrues from (fund_idx+1) through repay_idx inclusive
        for t in range(fund_idx + 1, min(repay_idx + 1, n)):
            land_interest[t] = land_loan_amount * ll_monthly_rate

        # Repay principal
        if repay_idx < n:
            land_repayment[repay_idx] = land_loan_amount

        # Balance array: loan_amount while outstanding, 0 after repayment
        for t in range(n):
            if fund_idx <= t < repay_idx:
                land_balance[t] = land_loan_amount

    # ── Construction Loan ─────────────────────────────────────────────────────
    total_costs       = layer0["total_costs"]
    ltc_base          = total_costs - land_cost      # "excluding land"
    const_commitment  = 0.0
    cap_interest_total = 0.0   # tracked for reporting

    if cl.enabled and ltc_base > 0:
        if cl.rate_type == "fixed":
            cl_ann_rate = cl.rate
        else:
            cl_ann_rate = cl.sofr_rate + cl.rate
        cl_monthly_rate = cl_ann_rate / 12.0

        const_commitment = cl.ltc * ltc_base
        cl_orig_fee      = const_commitment * cl.origination_fee_pct

        ci = construction_start_idx
        ce = construction_end_idx
        fc = min(final_closing_idx, n - 1)

        if ci < n:
            orig_fees[ci] += cl_orig_fee

        # Total hard cost drawn in construction window (normalisation base)
        total_hard = sum(
            cost_hard[t] for t in range(ci, min(ce, n))
        )

        balance = 0.0
        dur = ce - ci

        # ── Draws + interest during construction ──────────────────────────────
        for i in range(dur):
            t = ci + i
            if t >= n:
                break

            # Interest on beginning-of-month balance
            interest = balance * cl_monthly_rate

            # Draw proportional to this month's hard cost share
            if total_hard > 0:
                draw = (cost_hard[t] / total_hard) * const_commitment
            else:
                draw = const_commitment / dur if dur > 0 else 0.0

            const_draws[t] = draw

            if cl.interest_reserve_type == "capitalized":
                cap_interest_total += interest
                balance = balance + draw + interest   # no cash outflow
            else:
                const_interest[t] = interest          # cash outflow
                balance            = balance + draw

            const_balance[t] = balance

        # ── Gap period: interest accrues, no draws ─────────────────────────────
        for t in range(ce, min(fc + 1, n)):
            interest = balance * cl_monthly_rate
            if cl.interest_reserve_type == "capitalized":
                cap_interest_total += interest
                balance += interest
            else:
                const_interest[t] = interest
            const_balance[t] = balance

        # ── Full repayment at final closing ───────────────────────────────────
        if fc >= 0:
            const_repayment[fc] = balance

    # ── Aggregate arrays ──────────────────────────────────────────────────────
    total_debt_proceeds = [
        land_proceeds[t] + const_draws[t]
        for t in range(n)
    ]

    total_debt_service = [
        land_interest[t]  + land_repayment[t]
        + const_interest[t] + const_repayment[t]
        + orig_fees[t]
        for t in range(n)
    ]

    # Identity: LFCF = UFCF + proceeds - service  (holds exactly by construction)
    levered_fcf = [
        ufcf[t] + total_debt_proceeds[t] - total_debt_service[t]
        for t in range(n)
    ]

    # ── Scalars ───────────────────────────────────────────────────────────────
    total_land_interest   = sum(land_interest)
    total_const_interest  = (
        sum(const_interest)           # cash-pay portion
        + cap_interest_total          # capitalized portion (paid at closing)
    )
    total_interest_paid   = total_land_interest + total_const_interest
    total_equity_required = abs(sum(cf for cf in levered_fcf if cf < 0))
    peak_debt_balance     = max(const_balance) if const_balance else 0.0

    return {
        # ── Monthly arrays ────────────────────────────────────────────────────
        "land_loan_proceeds":      land_proceeds,
        "land_loan_interest":      land_interest,
        "land_loan_repayment":     land_repayment,
        "land_loan_balance":       land_balance,
        "const_loan_draws":        const_draws,
        "const_loan_interest":     const_interest,
        "const_loan_repayment":    const_repayment,
        "const_loan_balance":      const_balance,
        "total_debt_proceeds":     total_debt_proceeds,
        "total_debt_service":      total_debt_service,
        "levered_free_cash_flow":  levered_fcf,
        # ── Scalars ───────────────────────────────────────────────────────────
        "land_loan_amount":        land_loan_amount,
        "const_loan_commitment":   const_commitment,
        "total_interest_paid":     total_interest_paid,
        "total_equity_required":   total_equity_required,
        "peak_debt_balance":       peak_debt_balance,
        # ── Pass-through for downstream layers ────────────────────────────────
        "construction_start_idx":  construction_start_idx,
        "construction_end_idx":    construction_end_idx,
        "final_closing_idx":       final_closing_idx,
        "total_gross_revenue":     layer0["total_gross_revenue"],
        "total_costs":             layer0["total_costs"],
        "net_profit":              layer0["net_profit"],
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from api.schemas.project import ProjectConfig
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.utils.date_utils import add_months, total_model_months
    from excel_engine.utils.irr import calculate_irr

    SEP = "=" * 60
    print(SEP)
    print("TEST: Layer 2 -- Senior Debt (Austin Condo Template)")
    print(SEP)

    config = ProjectConfig()
    n      = total_model_months(config)
    phase  = config.phases[0]
    l0     = calculate_layer0(phase, config.model_start_date, n)
    result = calculate_layer2(l0, phase, config.model_start_date, n)

    lfcf = result["levered_free_cash_flow"]
    ufcf = l0["ufcf"]

    # ── Key metrics ───────────────────────────────────────────────────────────
    print(f"\n  Max land loan balance    = ${max(result['land_loan_balance']):>14,.0f}")
    print(f"  Max const loan balance   = ${result['peak_debt_balance']:>14,.0f}")
    print(f"  Total interest paid      = ${result['total_interest_paid']:>14,.0f}")
    print(f"    Land loan interest     = ${sum(result['land_loan_interest']):>14,.0f}")
    print(f"    Construction interest  = ${result['total_interest_paid'] - sum(result['land_loan_interest']):>14,.0f}")
    print(f"  Const loan commitment    = ${result['const_loan_commitment']:>14,.0f}")
    print(f"  Total equity required    = ${result['total_equity_required']:>14,.0f}")

    ul_irr = calculate_irr(ufcf)
    lv_irr = calculate_irr(lfcf)
    print(f"\n  Unlevered IRR            = {ul_irr:.2%}" if ul_irr else "\n  Unlevered IRR = None")
    print(f"  Levered IRR              = {lv_irr:.2%}" if lv_irr else "  Levered IRR = None")

    # ── Sample cash flows ─────────────────────────────────────────────────────
    print(f"\n  Monthly detail (selected months):")
    print(f"  {'Mo':>3}  {'Date':<12}  {'UFCF':>13}  {'+ Proceeds':>13}  {'- Service':>13}  {'= LFCF':>13}")
    print(f"  {'-'*3}  {'-'*12}  {'-'*13}  {'-'*13}  {'-'*13}  {'-'*13}")

    sample_months = list(range(4)) + [
        result["construction_start_idx"],
        result["construction_start_idx"] + 1,
        result["final_closing_idx"] - 1,
        result["final_closing_idx"],
    ]
    for t in sample_months:
        if t < 0 or t >= n:
            continue
        label    = add_months(config.model_start_date, t)
        proceeds = result["total_debt_proceeds"][t]
        service  = result["total_debt_service"][t]
        print(
            f"  {t:>3}  {str(label):<12}  "
            f"{ufcf[t]:>13,.0f}  "
            f"{proceeds:>13,.0f}  "
            f"{service:>13,.0f}  "
            f"{lfcf[t]:>13,.0f}"
        )

    # ── Assertion 1: Identity holds exactly for every month ───────────────────
    print(f"\n  Checking LFCF = UFCF + proceeds - service for all {n} months...")
    max_err = 0.0
    for t in range(n):
        expected = ufcf[t] + result["total_debt_proceeds"][t] - result["total_debt_service"][t]
        err = abs(lfcf[t] - expected)
        if err > max_err:
            max_err = err
    assert max_err < 1e-6, f"Identity violation: max error = {max_err:.2e}"
    print(f"  PASS: max error across all months = {max_err:.2e}")

    # ── Assertion 2: Land loan funded at month 0, repaid at construction start ─
    fund_idx  = max(0, result["construction_start_idx"] - result["construction_start_idx"])
    assert result["land_loan_proceeds"][0] > 0, "Land loan must be funded at month 0"
    ci = result["construction_start_idx"]
    assert result["land_loan_repayment"][ci] > 0, \
        f"Land loan must be repaid at construction_start (month {ci})"
    print("  PASS: land loan funded at month 0, repaid at construction start")

    # ── Assertion 3: Construction draws only during construction period ────────
    ce = result["construction_end_idx"]
    assert all(result["const_loan_draws"][t] == 0.0 for t in range(ci)), \
        "No construction draws before construction start"
    assert sum(result["const_loan_draws"][ci:ce]) > 0, "Must draw during construction"
    print("  PASS: construction draws confined to construction period")

    # ── Assertion 4: Construction loan repaid at final closing only ───────────
    fc = result["final_closing_idx"]
    assert result["const_loan_repayment"][fc] > 0, "Loan must be repaid at final closing"
    assert sum(result["const_loan_repayment"][:fc]) == 0.0, "No early repayment"
    print("  PASS: construction loan repaid in full at final closing")

    # ── Assertion 5: Levered IRR > Unlevered IRR (positive leverage) ──────────
    assert lv_irr is not None and ul_irr is not None
    assert lv_irr > ul_irr, \
        f"Levered IRR ({lv_irr:.2%}) should exceed unlevered ({ul_irr:.2%})"
    print(f"  PASS: levered IRR ({lv_irr:.2%}) > unlevered IRR ({ul_irr:.2%})")

    # ── Assertion 6: Debt reduces equity vs all-cash ──────────────────────────
    unlevered_equity = abs(sum(cf for cf in ufcf if cf < 0))
    assert result["total_equity_required"] < unlevered_equity, \
        "Debt financing must reduce equity required"
    print(f"  PASS: equity required ${result['total_equity_required']:,.0f} "
          f"< all-cash ${unlevered_equity:,.0f}")

    print()
    print(SEP)
    print("All Layer 2 tests passed.")
    print(SEP)
