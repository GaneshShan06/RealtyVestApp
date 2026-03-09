"""
excel_engine.layers.layer3_mezz
================================
Layer 3: Mezzanine debt and preferred equity cash flows.

Public function:
    calculate_layer3(layer2_lfcf, phase_config, model_start_date, total_months) -> dict

If mezz.enabled == False (default for Austin Condo Template):
    - All mezz arrays are zero-filled
    - common_lfcf is a direct copy of layer2_lfcf

If mezz is enabled, overlays on layer2_lfcf:
    mezz_draws         -- funded at construction_start_idx
    mezz_interest_cash -- cash interest paid monthly (0 if PIK)
    mezz_repayment     -- full repayment at final_closing_idx
    mezz_balance       -- running balance (grows if PIK/hybrid)
    common_lfcf        -- layer2_lfcf + mezz_draws - mezz_interest_cash - mezz_repayment

Interest logic by payment_type:
    'pik':       balance[t] = balance[t-1] * (1 + monthly_rate)  [no cash out]
    'cash_pay':  interest_cash[t] = balance[t-1] * monthly_rate   [cash outflow]
    'hybrid':    split = cash_pay_pct cash + (1 - cash_pay_pct) PIK

Repayment: full outstanding balance (including all accrued PIK) at final_closing_idx.
"""

from __future__ import annotations

import math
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

def calculate_layer3(
    layer2_lfcf: list[float],
    phase_config: "Phase",
    model_start_date: "date",
    total_months: int,
) -> dict:
    """
    Overlay mezz debt / preferred equity on Layer 2 levered FCF.

    If mezz is disabled, returns layer2 LFCF unchanged.
    If enabled, calculates mezz draws, interest, repayment.
    Returns the residual cash flow to common equity.

    Parameters
    ----------
    layer2_lfcf      : list[float]  Monthly levered FCF array from Layer 2.
    phase_config     : Phase        Full phase configuration (timing + financing.mezz).
    model_start_date : date         Month-0 anchor date.
    total_months     : int          Length of all output arrays.

    Returns
    -------
    dict with keys:
        mezz_draws           list[float]   funded at construction_start_idx
        mezz_interest_cash   list[float]   cash interest outflow each month
        mezz_repayment       list[float]   outstanding balance repaid at final closing
        mezz_balance         list[float]   running balance (accretes if PIK)
        common_lfcf          list[float]   equity CF after mezz service
        mezz_amount          float         original principal (0 if disabled)
        mezz_total_interest  float         origination fee + cash interest + PIK accreted
        mezz_total_repaid    float         outstanding balance repaid at final closing
    """
    n      = total_months
    lfcf   = list(layer2_lfcf)          # local copy

    # ── Timing indices derived from phase_config ───────────────────────────────
    t_     = phase_config.timing
    mezz_c = phase_config.financing.mezz

    sales_start_idx = month_index(t_.sales_start_date, model_start_date)
    presale_pct     = t_.presale_pct_required
    dur             = t_.construction_duration_mo

    if presale_pct <= 0.0:
        pre_sale_months = 0
    elif presale_pct >= 1.0:
        pre_sale_months = dur
    else:
        pre_sale_months = math.ceil(presale_pct / (1.0 - presale_pct) * dur)

    ci = min(sales_start_idx + pre_sale_months, n - 1)   # construction_start_idx
    fc = min(ci + dur + t_.gap_to_closing_mo,   n - 1)   # final_closing_idx

    # ── Initialise arrays ─────────────────────────────────────────────────────
    mezz_draws     = [0.0] * n
    mezz_int_cash  = [0.0] * n
    mezz_repayment = [0.0] * n
    mezz_balance   = [0.0] * n

    if not mezz_c.enabled or mezz_c.amount <= 0:
        # Pass-through: common equity receives the full levered FCF unchanged
        return {
            "mezz_draws":          mezz_draws,
            "mezz_interest_cash":  mezz_int_cash,
            "mezz_repayment":      mezz_repayment,
            "mezz_balance":        mezz_balance,
            "common_lfcf":         lfcf,
            "mezz_amount":         0.0,
            "mezz_total_interest": 0.0,
            "mezz_total_repaid":   0.0,
        }

    # ── Mezz is enabled ───────────────────────────────────────────────────────
    monthly_rate = mezz_c.rate / 12.0
    orig_fee     = mezz_c.amount * mezz_c.origination_fee_pct

    # Funded at construction start; origination fee treated as cash cost at draw
    if 0 <= ci < n:
        mezz_draws[ci]    = mezz_c.amount
        mezz_int_cash[ci] = orig_fee       # charged immediately at funding

    # Accrue interest on outstanding balance from (ci+1) through fc inclusive
    balance = 0.0
    for t in range(n):
        if t == ci:
            balance = mezz_c.amount

        if balance > 0 and t > ci and t <= fc:
            interest = balance * monthly_rate

            if mezz_c.payment_type == "pik":
                balance += interest             # accretes; no cash outflow

            elif mezz_c.payment_type == "cash_pay":
                mezz_int_cash[t] = interest    # cash outflow; balance unchanged

            else:  # hybrid
                cash_portion      = interest * mezz_c.cash_pay_pct
                pik_portion       = interest - cash_portion
                mezz_int_cash[t]  = cash_portion
                balance          += pik_portion

        mezz_balance[t] = balance

    # Repay full outstanding balance (incl. accrued PIK) at final closing
    if 0 <= fc < n:
        mezz_repayment[fc] = balance
        mezz_balance[fc]   = 0.0           # cleared after repayment

    # common_lfcf: equity receives layer2_lfcf + draw − cash interest − repayment
    common_lfcf = [
        lfcf[t] + mezz_draws[t] - mezz_int_cash[t] - mezz_repayment[t]
        for t in range(n)
    ]

    # Total interest = origination fee + cash pay interest + PIK accreted in balance
    total_cash_and_fee = sum(mezz_int_cash)    # includes orig_fee at ci
    pik_accreted = (
        max(0.0, mezz_repayment[fc] - mezz_c.amount) if fc >= 0 else 0.0
    )
    total_interest = total_cash_and_fee + pik_accreted

    return {
        "mezz_draws":          mezz_draws,
        "mezz_interest_cash":  mezz_int_cash,
        "mezz_repayment":      mezz_repayment,
        "mezz_balance":        mezz_balance,
        "common_lfcf":         common_lfcf,
        "mezz_amount":         mezz_c.amount,
        "mezz_total_interest": total_interest,
        "mezz_total_repaid":   mezz_repayment[fc] if fc >= 0 else 0.0,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from api.schemas.project import MezzFinancing, PhaseFinancing, ProjectConfig
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.utils.date_utils import total_model_months
    from excel_engine.utils.irr import calculate_irr

    SEP = "=" * 60

    config = ProjectConfig()
    n      = total_model_months(config)
    phase  = config.phases[0]
    l0     = calculate_layer0(phase, config.model_start_date, n)
    l2     = calculate_layer2(l0, phase, config.model_start_date, n)
    lfcf   = l2["levered_free_cash_flow"]

    # ── Test A: mezz disabled (default) ───────────────────────────────────────
    print(SEP)
    print("TEST A: Layer 3 -- mezz disabled (default Austin template)")
    print(SEP)

    result_a = calculate_layer3(lfcf, phase, config.model_start_date, n)

    assert result_a["mezz_amount"]   == 0.0,  "mezz_amount should be 0 when disabled"
    assert result_a["mezz_total_interest"] == 0.0
    assert result_a["mezz_total_repaid"]   == 0.0
    assert all(v == 0.0 for v in result_a["mezz_draws"]),     "no mezz draws"
    assert all(v == 0.0 for v in result_a["mezz_repayment"]), "no mezz repayment"
    assert result_a["common_lfcf"] == lfcf, "common_lfcf must equal layer2 LFCF when disabled"
    print("  PASS: mezz disabled — common_lfcf == layer2 LFCF (unchanged)")

    # ── Test B: mezz enabled, PIK @ 12% ──────────────────────────────────────
    print()
    print(SEP)
    print("TEST B: Layer 3 -- $3,000,000 mezz, PIK @ 12%, 1.5% orig fee")
    print(SEP)

    # Build a modified phase with mezz enabled using Pydantic v2 model_copy()
    mezz_on      = MezzFinancing(
        enabled=True,
        structure="mezz_debt",
        amount=3_000_000.0,
        rate=0.12,
        payment_type="pik",
        origination_fee_pct=0.015,
    )
    fin_on       = phase.financing.model_copy(update={"mezz": mezz_on})
    phase_mezz   = phase.model_copy(update={"financing": fin_on})

    result_b = calculate_layer3(lfcf, phase_mezz, config.model_start_date, n)

    # Derive the same indices to check values
    import math as _math
    t_     = phase.timing
    s_idx  = month_index(t_.sales_start_date, config.model_start_date)
    psp    = t_.presale_pct_required
    dur    = t_.construction_duration_mo
    pre    = _math.ceil(psp / (1 - psp) * dur)
    ci     = s_idx + pre
    fc     = ci + dur + t_.gap_to_closing_mo

    print(f"  construction_start_idx  = {ci}")
    print(f"  final_closing_idx       = {fc}")
    print(f"  Mezz drawn  (month {ci:>2}): ${result_b['mezz_draws'][ci]:>12,.0f}")
    print(f"  Mezz repaid (month {fc:>2}): ${result_b['mezz_repayment'][fc]:>12,.0f}")
    print(f"  Origination fee:          ${3_000_000 * 0.015:>12,.0f}")
    print(f"  PIK accreted:             ${result_b['mezz_repayment'][fc] - 3_000_000:>12,.0f}")
    print(f"  Total interest (all-in):  ${result_b['mezz_total_interest']:>12,.0f}")

    dur_months        = fc - ci
    expected_repayment = 3_000_000 * (1 + 0.12 / 12) ** dur_months
    print(f"  Expected repayment (theory): ${expected_repayment:>12,.0f}")

    assert result_b["mezz_draws"][ci] == 3_000_000.0, \
        "Mezz must be drawn at construction_start_idx"
    assert result_b["mezz_repayment"][fc] > 3_000_000.0, \
        "PIK: repayment must exceed original principal"
    assert abs(result_b["mezz_repayment"][fc] - expected_repayment) < 1.0, \
        (f"PIK balance mismatch: "
         f"got {result_b['mezz_repayment'][fc]:,.0f} vs {expected_repayment:,.0f}")

    # Mezz draw increases common_lfcf at ci; repayment reduces it at fc
    assert result_b["common_lfcf"][ci] > lfcf[ci], \
        "Mezz draw should increase common_lfcf at construction start"
    assert result_b["common_lfcf"][fc] < lfcf[fc], \
        "Mezz repayment should reduce common_lfcf at final closing"

    # mezz_int_cash must be zero for every non-ci month in a pure PIK deal
    for t in range(n):
        if t != ci:
            assert result_b["mezz_interest_cash"][t] == 0.0, \
                f"PIK: no cash interest at month {t} (only orig fee at ci)"

    irr_no_mezz = calculate_irr(lfcf)
    irr_mezz    = calculate_irr(result_b["common_lfcf"])
    print()
    print(f"  Levered IRR (no mezz): "
          f"{irr_no_mezz:.2%}" if irr_no_mezz else "  Levered IRR (no mezz): N/A")
    print(f"  Levered IRR (mezz):    "
          f"{irr_mezz:.2%}"    if irr_mezz    else "  Levered IRR (mezz): N/A")
    print("  PASS: PIK mechanics correct")

    print()
    print(SEP)
    print("All Layer 3 tests passed.")
    print(SEP)
