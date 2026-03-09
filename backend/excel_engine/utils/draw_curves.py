"""
excel_engine.utils.draw_curves
================================
Construction cost draw curve generators.

All functions return a list[float] of monthly draw *amounts* (not percentages)
whose values sum to exactly total_cost within $1 floating-point tolerance.
The rounding residual is absorbed into the final month so the sum is exact.

Draw curve shapes (visualised for a 12-month construction period):
    s_curve      ▁▂▄▆█▇▅▃▂▁  slow-fast-slow (most realistic)
    linear       ▄▄▄▄▄▄▄▄▄▄  equal every month
    front_loaded ▇▆▅▄▃▂▂▁▁▁  heavier early spend
    back_loaded  ▁▁▁▂▂▃▄▅▆▇  heavier late spend
    manual       user-defined percentages
"""

from __future__ import annotations

from typing import Optional

from scipy.stats import beta as _beta_dist


# ──────────────────────────────────────────────────────────────────────────────
# Internal helper
# ──────────────────────────────────────────────────────────────────────────────

def _beta_curve_draws(
    total_cost: float,
    duration_months: int,
    alpha: float,
    beta: float,
) -> list[float]:
    """
    Core beta-distribution draw curve used by all shaped variants.

    Algorithm (from docs/ARCHITECTURE.md verbatim):
        x           = [i / duration for i in range(1, duration+1)]
        cdf         = [beta_cdf(xi, alpha, beta) for xi in x]
        monthly_pct = [cdf[0]] + [cdf[i] - cdf[i-1] for i in range(1, len(cdf))]
        draws       = [total_cost * p for p in monthly_pct]

    The last draw is adjusted by the floating-point residual so that
    sum(draws) == total_cost exactly (within machine epsilon).
    """
    if duration_months < 1:
        raise ValueError(f"duration_months must be >= 1, got {duration_months}")
    if total_cost < 0:
        raise ValueError(f"total_cost must be >= 0, got {total_cost}")
    if total_cost == 0:
        return [0.0] * duration_months

    x = [i / duration_months for i in range(1, duration_months + 1)]
    cdf = [float(_beta_dist.cdf(xi, alpha, beta)) for xi in x]

    # Monthly incremental percentages from the CDF
    monthly_pct = [cdf[0]] + [cdf[i] - cdf[i - 1] for i in range(1, len(cdf))]

    draws = [total_cost * p for p in monthly_pct]

    # Rounding correction: absorb any floating-point residual into last month
    residual = total_cost - sum(draws)
    draws[-1] += residual

    return draws


# ──────────────────────────────────────────────────────────────────────────────
# Public curve functions
# ──────────────────────────────────────────────────────────────────────────────

def s_curve_draws(
    total_cost: float,
    duration_months: int,
    alpha: float = 2.5,
    beta: float = 2.5,
) -> list[float]:
    """
    S-curve draw schedule using a symmetric beta distribution (default α=β=2.5).

    Models realistic construction spending: slow mobilisation at the start,
    peak spend in the middle third, tapering off as the project nears completion.
    This is the default and most commonly used curve type.

    Parameters
    ----------
    total_cost      : Total hard construction cost to distribute ($)
    duration_months : Construction period length in months
    alpha, beta     : Beta distribution shape parameters (default 2.5/2.5 = symmetric)

    Returns
    -------
    list[float] of length duration_months, summing exactly to total_cost.
    """
    return _beta_curve_draws(total_cost, duration_months, alpha, beta)


def linear_draws(total_cost: float, duration_months: int) -> list[float]:
    """
    Linear (equal) draw schedule.

    Each month receives an equal share of total_cost.
    Simple but unrealistic — useful as a conservative or benchmark scenario.

    Returns
    -------
    list[float] of length duration_months, summing exactly to total_cost.
    """
    if duration_months < 1:
        raise ValueError(f"duration_months must be >= 1, got {duration_months}")
    if total_cost == 0:
        return [0.0] * duration_months

    monthly = total_cost / duration_months
    draws = [monthly] * duration_months

    # Absorb rounding residual into last month
    draws[-1] += total_cost - sum(draws)
    return draws


def front_loaded_draws(total_cost: float, duration_months: int) -> list[float]:
    """
    Front-loaded draw schedule (alpha=2.0, beta=4.0).

    More spending in the early months — models projects with heavy
    site-work, foundations, and structural steel up front.
    """
    return _beta_curve_draws(total_cost, duration_months, alpha=2.0, beta=4.0)


def back_loaded_draws(total_cost: float, duration_months: int) -> list[float]:
    """
    Back-loaded draw schedule (alpha=4.0, beta=2.0).

    More spending in the later months — models projects where
    finishes, MEP, and fit-out dominate the cost.
    """
    return _beta_curve_draws(total_cost, duration_months, alpha=4.0, beta=2.0)


def get_draw_curve(
    curve_type: str,
    total_cost: float,
    duration_months: int,
    manual: Optional[list[float]] = None,
) -> list[float]:
    """
    Dispatcher — routes to the correct draw curve function.

    Parameters
    ----------
    curve_type      : One of 's_curve', 'linear', 'front_loaded', 'back_loaded', 'manual'
    total_cost      : Total hard construction cost ($)
    duration_months : Construction period in months
    manual          : For curve_type='manual' only — list of monthly percentages
                      (decimals summing to 1.0). Length must equal duration_months.

    Returns
    -------
    list[float] of length duration_months, summing exactly to total_cost.

    Raises
    ------
    ValueError  if curve_type is unrecognised, or if manual is required but missing/invalid.
    """
    dispatch = {
        "s_curve":     lambda: s_curve_draws(total_cost, duration_months),
        "linear":      lambda: linear_draws(total_cost, duration_months),
        "front_loaded": lambda: front_loaded_draws(total_cost, duration_months),
        "back_loaded":  lambda: back_loaded_draws(total_cost, duration_months),
    }

    if curve_type == "manual":
        if manual is None:
            raise ValueError("curve_type='manual' requires a manual percentage list")
        if len(manual) != duration_months:
            raise ValueError(
                f"manual list length ({len(manual)}) must equal "
                f"duration_months ({duration_months})"
            )
        total_pct = sum(manual)
        if abs(total_pct - 1.0) > 0.01:
            raise ValueError(
                f"manual percentages must sum to 1.0 (got {total_pct:.4f})"
            )
        draws = [total_cost * p for p in manual]
        draws[-1] += total_cost - sum(draws)
        return draws

    if curve_type not in dispatch:
        valid = list(dispatch.keys()) + ["manual"]
        raise ValueError(
            f"Unknown curve_type '{curve_type}'. Valid options: {valid}"
        )

    return dispatch[curve_type]()


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":

    SEP = "=" * 60
    TOTAL = 10_000_000.0
    MONTHS = 24

    # ── Test 1: S-curve shape and sum ─────────────────────────────────────────
    print(SEP)
    print("TEST 1: S-curve — $10M over 24 months")
    print(SEP)

    draws = s_curve_draws(TOTAL, MONTHS)

    print(f"\n  Monthly draws ($000s):\n")
    print(f"  {'Mo':>3}  {'Draw ($)':>14}  {'Cumul ($)':>14}  {'Cumul %':>8}  Shape")
    print(f"  {'-'*3}  {'-'*14}  {'-'*14}  {'-'*8}  -----")
    cumul = 0.0
    bar_scale = max(draws) / 20  # normalise bar to 20 chars wide
    for i, d in enumerate(draws, 1):
        cumul += d
        bar = "#" * max(1, round(d / bar_scale))
        print(f"  {i:>3}  {d:>14,.0f}  {cumul:>14,.0f}  {cumul/TOTAL:>7.1%}  {bar}")

    total_drawn = sum(draws)
    print(f"\n  Sum of draws = ${total_drawn:,.2f}")
    print(f"  Residual     = ${total_drawn - TOTAL:+.4f}")

    # Assertions from tasks/01_excel_engine.md
    assert abs(total_drawn - TOTAL) < 1.0, \
        f"Sum must equal $10M within $1 (got residual ${total_drawn - TOTAL:+.4f})"
    assert draws[0] < draws[12], \
        f"Slow start violated: month 1 ({draws[0]:,.0f}) >= month 13 ({draws[12]:,.0f})"
    assert draws[12] > draws[23], \
        f"Slow finish violated: month 13 ({draws[12]:,.0f}) <= month 24 ({draws[23]:,.0f})"
    print("\n  PASS: sum within $1, draws[0] < draws[12], draws[12] > draws[23]")

    # ── Test 2: Linear ────────────────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 2: Linear — $10M over 24 months")
    print(SEP)

    lin = linear_draws(TOTAL, MONTHS)
    lin_sum = sum(lin)
    expected_monthly = TOTAL / MONTHS
    print(f"  Each month: ${lin[0]:,.2f}  (expected ${expected_monthly:,.2f})")
    print(f"  Sum:        ${lin_sum:,.2f}")
    assert abs(lin_sum - TOTAL) < 1.0
    # All values should be equal (last may differ by rounding residual)
    for i in range(MONTHS - 1):
        assert abs(lin[i] - lin[i + 1]) < 1.0, f"Month {i+1} and {i+2} differ by more than $1"
    print("  PASS: all months equal, sum correct")

    # ── Test 3: Front-loaded shape ────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 3: Front-loaded — heavier early spend")
    print(SEP)

    fl = front_loaded_draws(TOTAL, MONTHS)
    fl_sum = sum(fl)
    fl_first_half = sum(fl[:MONTHS // 2])
    fl_second_half = sum(fl[MONTHS // 2:])
    print(f"  Month  1: ${fl[0]:>12,.0f}")
    print(f"  Month 12: ${fl[11]:>12,.0f}  (peak is ~25% through = month 6)")
    print(f"  Month 24: ${fl[23]:>12,.0f}")
    print(f"  First half spend:  ${fl_first_half:>12,.0f}  ({fl_first_half/TOTAL:.1%})")
    print(f"  Second half spend: ${fl_second_half:>12,.0f}  ({fl_second_half/TOTAL:.1%})")
    print(f"  Sum:               ${fl_sum:>12,.0f}")
    assert abs(fl_sum - TOTAL) < 1.0
    # "Front-loaded" = more than 50% of spend in the first half of the period
    assert fl_first_half > fl_second_half, \
        f"Front-loaded: first-half spend ({fl_first_half:,.0f}) should exceed second-half ({fl_second_half:,.0f})"
    # Last month should be small (beta tail tapers to zero when alpha > 1)
    assert fl[23] < fl[11], "Month 24 should be less than month 12"
    print("  PASS: >50% of spend in first half, sum correct")

    # ── Test 4: Back-loaded shape ─────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 4: Back-loaded — heavier late spend")
    print(SEP)

    bl = back_loaded_draws(TOTAL, MONTHS)
    bl_sum = sum(bl)
    bl_first_half = sum(bl[:MONTHS // 2])
    bl_second_half = sum(bl[MONTHS // 2:])
    print(f"  Month  1: ${bl[0]:>12,.0f}")
    print(f"  Month 12: ${bl[11]:>12,.0f}  (peak is ~75% through = month 18)")
    print(f"  Month 24: ${bl[23]:>12,.0f}")
    print(f"  First half spend:  ${bl_first_half:>12,.0f}  ({bl_first_half/TOTAL:.1%})")
    print(f"  Second half spend: ${bl_second_half:>12,.0f}  ({bl_second_half/TOTAL:.1%})")
    print(f"  Sum:               ${bl_sum:>12,.0f}")
    assert abs(bl_sum - TOTAL) < 1.0
    # "Back-loaded" = more than 50% of spend in the second half of the period
    assert bl_second_half > bl_first_half, \
        f"Back-loaded: second-half spend ({bl_second_half:,.0f}) should exceed first-half ({bl_first_half:,.0f})"
    assert bl[0] < bl[11], "Month 1 should be less than month 12"
    print("  PASS: >50% of spend in second half, sum correct")

    # ── Test 5: Manual curve ──────────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 5: Manual curve — 3-month project, custom percentages")
    print(SEP)

    manual_pcts = [0.20, 0.50, 0.30]
    man = get_draw_curve("manual", 1_000_000.0, 3, manual=manual_pcts)
    print(f"  pcts:  {manual_pcts}")
    print(f"  draws: {[f'${d:,.0f}' for d in man]}")
    print(f"  sum:   ${sum(man):,.0f}")
    assert abs(sum(man) - 1_000_000) < 1.0
    assert abs(man[0] - 200_000) < 1.0
    assert abs(man[1] - 500_000) < 1.0
    print("  PASS")

    # ── Test 6: Dispatcher routing ────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 6: Dispatcher — all curve types")
    print(SEP)

    for ct in ["s_curve", "linear", "front_loaded", "back_loaded"]:
        d = get_draw_curve(ct, TOTAL, MONTHS)
        assert len(d) == MONTHS
        assert abs(sum(d) - TOTAL) < 1.0
        print(f"  {ct:<15}  len={len(d)}  sum=${sum(d):>14,.2f}  PASS")

    # Bad curve type
    try:
        get_draw_curve("unknown_type", TOTAL, MONTHS)
        print("  FAIL: should have raised ValueError")
    except ValueError as e:
        print(f"  Unknown type rejected: {e}")
        print("  PASS")

    # Manual without providing list
    try:
        get_draw_curve("manual", TOTAL, MONTHS, manual=None)
        print("  FAIL: should have raised ValueError")
    except ValueError as e:
        print(f"  Manual without list rejected correctly")
        print("  PASS")

    # ── Test 7: Edge cases ────────────────────────────────────────────────────
    print()
    print(SEP)
    print("TEST 7: Edge cases — zero cost, 1-month duration")
    print(SEP)

    zero_draws = s_curve_draws(0.0, 12)
    assert all(d == 0.0 for d in zero_draws)
    assert len(zero_draws) == 12
    print(f"  Zero cost (12 months): all zeros — PASS")

    one_month = s_curve_draws(5_000_000.0, 1)
    assert len(one_month) == 1
    assert abs(one_month[0] - 5_000_000.0) < 1.0
    print(f"  1-month duration: draw=${one_month[0]:,.0f} — PASS")

    print()
    print(SEP)
    print("All tests passed.")
    print(SEP)
