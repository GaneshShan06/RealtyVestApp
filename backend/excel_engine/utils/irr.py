"""
excel_engine.utils.irr
========================
IRR, equity multiple, and return metric calculations.

All functions are pure (no side effects) and handle degenerate inputs
without raising exceptions — they return None instead, so callers
can display "—" in the UI rather than crashing.

Percentage convention: all inputs and outputs are decimals.
    0.08 = 8%    never    8
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np
import numpy_financial as npf


# ──────────────────────────────────────────────────────────────────────────────
# Public functions
# ──────────────────────────────────────────────────────────────────────────────

def calculate_irr(cash_flows: list[float]) -> Optional[float]:
    """
    Calculate the annualised IRR from a monthly cash flow array.

    Steps:
        1. Guard against degenerate inputs (empty, all-zero, no sign change)
        2. Compute monthly IRR via numpy_financial.irr()
        3. Check for non-convergence (NaN, None, or implausibly extreme value)
        4. Annualise: annual_irr = (1 + monthly_irr)^12 - 1

    Parameters
    ----------
    cash_flows : list[float]
        Monthly cash flows. Negative = capital outflow, positive = inflow.
        Typically: early months negative (investment), later months positive
        (distributions / closing proceeds).

    Returns
    -------
    float | None
        Annualised IRR as a decimal (e.g. 0.2247 = 22.47%).
        Returns None on any failure — caller should display "—" not crash.

    Known test case
    ---------------
        cash_flows = [-1_000_000] + [0]*23 + [1_500_000]
        Expected:  ~0.2247  (22.47% annual)
        Verify:    0.22 < result < 0.23
    """
    if not cash_flows:
        return None

    # Must have at least one sign change — otherwise no IRR exists
    has_negative = any(cf < 0 for cf in cash_flows)
    has_positive = any(cf > 0 for cf in cash_flows)
    if not has_negative or not has_positive:
        return None

    # All-zero array (after the sign-change check, but just in case)
    if all(cf == 0 for cf in cash_flows):
        return None

    try:
        monthly_irr = npf.irr(cash_flows)
    except Exception:
        return None

    # numpy_financial may return nan on non-convergence
    if monthly_irr is None:
        return None
    if isinstance(monthly_irr, float) and (math.isnan(monthly_irr) or math.isinf(monthly_irr)):
        return None
    # numpy may return a numpy scalar — handle both
    try:
        monthly_irr = float(monthly_irr)
    except (TypeError, ValueError):
        return None
    if math.isnan(monthly_irr) or math.isinf(monthly_irr):
        return None

    # Sanity-check: monthly IRR must be > -1 (can't lose more than 100%)
    # and < 1 (100% monthly = absurd, flags non-convergence)
    if monthly_irr <= -1.0 or monthly_irr >= 1.0:
        return None

    annual_irr = (1.0 + monthly_irr) ** 12 - 1.0
    return annual_irr


def equity_multiple(cash_flows: list[float]) -> Optional[float]:
    """
    Calculate the equity multiple (total value multiple, TVM) from a cash flow array.

    Formula:
        EM = sum(positive cash flows) / abs(sum(negative cash flows))

    An EM of 2.0x means every dollar invested returned two dollars.

    Parameters
    ----------
    cash_flows : list[float]

    Returns
    -------
    float | None
        Equity multiple as an absolute number (e.g. 1.85 = 1.85x).
        Returns None if no capital was invested (no negative cash flows).
    """
    if not cash_flows:
        return None

    invested = abs(sum(cf for cf in cash_flows if cf < 0))
    returned = sum(cf for cf in cash_flows if cf > 0)

    if invested == 0:
        return None

    return returned / invested


def profit_margin(net_profit: float, gross_revenue: float) -> Optional[float]:
    """
    Calculate the profit margin as a decimal.

    Formula:
        margin = net_profit / gross_revenue

    Parameters
    ----------
    net_profit    : float  Total net profit ($)
    gross_revenue : float  Total gross revenue ($)

    Returns
    -------
    float | None
        Profit margin as a decimal (e.g. 0.22 = 22%).
        Returns None if gross_revenue is zero.
    """
    if gross_revenue == 0:
        return None
    return net_profit / gross_revenue


def development_yield(stabilized_noi: float, total_cost: float) -> Optional[float]:
    """
    Calculate the development yield (BTR / apartment assets only).

    Formula:
        yield = stabilized_noi / total_cost

    This is the going-in cap rate on cost — a key underwriting metric for
    build-to-rent projects. Typical range: 5–7%.

    Parameters
    ----------
    stabilized_noi : float  Stabilised annual net operating income ($)
    total_cost     : float  Total all-in project cost ($)

    Returns
    -------
    float | None
        Development yield as a decimal (e.g. 0.062 = 6.2%).
        Returns None if total_cost is zero.
    """
    if total_cost == 0:
        return None
    return stabilized_noi / total_cost


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":

    SEP = "=" * 60

    # ── Test 1: Known IRR case from tasks/01_excel_engine.md ─────────────────
    print(SEP)
    print("TEST 1: Known IRR — invest $1M, receive $1.5M at month 24")
    print(SEP)
    flows = [-1_000_000] + [0] * 23 + [1_500_000]
    result = calculate_irr(flows)
    print(f"  cash_flows[:3]  = {flows[:3]}")
    print(f"  cash_flows[-3:] = {flows[-3:]}")
    print(f"  Annual IRR      = {result:.4f}  ({result*100:.2f}%)")
    assert result is not None, "IRR should not be None"
    assert 0.22 < result < 0.23, f"Expected ~22.47%, got {result*100:.2f}%"
    print("  PASS: 0.22 < IRR < 0.23")

    # ── Test 2: Shorter hold — invest $1M, receive $2M at month 12 ───────────
    print()
    print(SEP)
    print("TEST 2: Short hold — invest $1M, receive $2M at month 12")
    print(SEP)
    flows2 = [-1_000_000] + [0] * 11 + [2_000_000]
    result2 = calculate_irr(flows2)
    print(f"  Annual IRR = {result2:.4f}  ({result2*100:.2f}%)")
    assert result2 is not None
    # 2x in 12 months monthly = 2^(1/12)-1 per month; annual = 100%
    assert 0.99 < result2 < 1.01, f"Expected ~100%, got {result2*100:.2f}%"
    print("  PASS: IRR ~100% (doubles in 12 months)")

    # ── Test 3: Edge cases ────────────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 3: Edge cases — all zeros, no sign change, empty")
    print(SEP)

    r_zeros = calculate_irr([0.0] * 24)
    print(f"  All-zero flows:        {r_zeros}   (expected None)")
    assert r_zeros is None

    r_all_neg = calculate_irr([-1_000_000] * 12)
    print(f"  All-negative flows:    {r_all_neg}   (expected None)")
    assert r_all_neg is None

    r_all_pos = calculate_irr([500_000] * 12)
    print(f"  All-positive flows:    {r_all_pos}   (expected None)")
    assert r_all_pos is None

    r_empty = calculate_irr([])
    print(f"  Empty list:            {r_empty}   (expected None)")
    assert r_empty is None

    print("  PASS: all edge cases return None")

    # ── Test 4: Equity multiple ───────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 4: Equity multiple")
    print(SEP)

    em_flows = [-1_000_000, -500_000, 0, 0, 2_100_000]
    em = equity_multiple(em_flows)
    print(f"  invested = $1,500,000  returned = $2,100,000")
    print(f"  Equity Multiple = {em:.4f}x  (expected 1.4000x)")
    assert em is not None
    assert abs(em - 1.4) < 0.0001, f"Expected 1.4x, got {em:.4f}x"
    print("  PASS")

    em_none = equity_multiple([0.0, 500_000, 1_000_000])
    print(f"  No investment flows:  {em_none}   (expected None)")
    assert em_none is None
    print("  PASS: division-by-zero guarded")

    # ── Test 5: Profit margin ─────────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 5: Profit margin")
    print(SEP)

    pm = profit_margin(14_800_000, 67_200_000)
    print(f"  net_profit=$14.8M  gross_revenue=$67.2M")
    print(f"  Profit Margin = {pm:.4f}  ({pm*100:.2f}%)")
    assert pm is not None
    assert abs(pm - (14_800_000 / 67_200_000)) < 1e-9
    print("  PASS")

    pm_zero = profit_margin(1_000_000, 0)
    print(f"  Zero revenue:  {pm_zero}   (expected None)")
    assert pm_zero is None
    print("  PASS: zero-revenue guarded")

    # ── Test 6: Development yield ─────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 6: Development yield (BTR)")
    print(SEP)

    dy = development_yield(3_200_000, 52_000_000)
    print(f"  stabilized_noi=$3.2M  total_cost=$52M")
    print(f"  Development Yield = {dy:.4f}  ({dy*100:.2f}%)")
    assert dy is not None
    assert abs(dy - (3_200_000 / 52_000_000)) < 1e-9
    print("  PASS")

    print()
    print(SEP)
    print("All tests passed.")
    print(SEP)
