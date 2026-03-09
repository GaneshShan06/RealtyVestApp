"""
excel_engine.utils.date_utils
================================
Date arithmetic utilities for building the monthly model time axis.

All month calculations are based on year+month only — the day component
is ignored when computing month indices. This is appropriate for a monthly
cash flow model where every date is assumed to represent the first day of
that calendar month.

Month index convention:
    month 0  =  model_start_date
    month 1  =  model_start_date + 1 calendar month
    month t  =  model_start_date + t calendar months
"""

from __future__ import annotations

import calendar
import math
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Imported only for type hints — avoids circular imports at runtime
    from api.schemas.project import ProjectConfig

# Abbreviated month names used in Excel column headers
_MONTH_ABBREV = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


# ──────────────────────────────────────────────────────────────────────────────
# Public functions
# ──────────────────────────────────────────────────────────────────────────────

def months_between(date1: date, date2: date) -> int:
    """
    Return the signed number of whole calendar months from date1 to date2.

    Only year and month are considered — the day component is ignored.
    Result is positive when date2 is later, negative when earlier.

    Examples
    --------
        months_between(2025-01-01, 2025-03-01) →  2
        months_between(2025-03-01, 2025-01-01) → -2
        months_between(2025-01-15, 2025-03-20) →  2  (days ignored)
    """
    return (date2.year - date1.year) * 12 + (date2.month - date1.month)


def add_months(d: date, months: int) -> date:
    """
    Return a new date exactly `months` calendar months after d.

    Supports negative values (subtracting months).
    The day is clamped to the last valid day of the target month —
    e.g. Jan 31 + 1 month → Feb 28/29, not an error.

    Examples
    --------
        add_months(2025-01-01, 24) → 2027-01-01
        add_months(2025-01-31,  1) → 2025-02-28
        add_months(2025-03-01, -2) → 2025-01-01
    """
    total_months = d.month - 1 + months
    year = d.year + total_months // 12
    month = total_months % 12 + 1
    # Clamp day to last valid day of target month (handles e.g. Jan 31 → Feb 28)
    last_day = calendar.monthrange(year, month)[1]
    day = min(d.day, last_day)
    return date(year, month, day)


def month_index(d: date, model_start_date: date) -> int:
    """
    Return the 0-based month index of d relative to model_start_date.

    month_index(model_start_date, model_start_date) == 0
    month_index(model_start_date + 1 month, model_start_date) == 1

    Negative values are valid — they indicate a date before the model starts
    (e.g. a land close before the nominal model start date).

    Examples
    --------
        month_index(2025-03-01, 2025-01-01) →  2
        month_index(2025-01-01, 2025-01-01) →  0
        month_index(2024-12-01, 2025-01-01) → -1
    """
    return months_between(model_start_date, d)


def generate_month_labels(start_date: date, num_months: int) -> list[str]:
    """
    Generate a list of Excel-style month column headers.

    Format: "{Mon}-{YY}"  e.g. "Jan-25", "Feb-25", ..., "Dec-26"

    Parameters
    ----------
    start_date  : First month (day component ignored)
    num_months  : Number of labels to generate

    Returns
    -------
    list[str] of length num_months

    Examples
    --------
        generate_month_labels(2025-01-01, 3) → ["Jan-25", "Feb-25", "Mar-25"]
        generate_month_labels(2025-11-01, 4) → ["Nov-25", "Dec-25", "Jan-26", "Feb-26"]
    """
    labels = []
    for i in range(num_months):
        d = add_months(start_date, i)
        label = f"{_MONTH_ABBREV[d.month - 1]}-{d.year % 100:02d}"
        labels.append(label)
    return labels


def total_model_months(config: "ProjectConfig") -> int:
    """
    Calculate the total number of monthly columns needed for the full model.

    For each phase, computes:
        1. pre_sale_months  — derived from presale_pct and construction duration
           formula: ceil(presale_pct / (1 - presale_pct) * construction_duration_mo)
           (ensures uniform absorption rate across pre-sale + construction periods)
        2. construction_start = sales_start + pre_sale_months
        3. construction_end   = construction_start + construction_duration_mo
        4. last_cashflow_date:
             condo/townhome/mixed_use: construction_end + gap_to_closing_mo
             btr: construction_end + months_to_stabilization + hold_period_years * 12

    Result = max(last_cashflow_date across all phases), converted to a month
    index relative to model_start_date, plus a 3-month safety buffer.

    Parameters
    ----------
    config : ProjectConfig

    Returns
    -------
    int  Total number of months (columns) for the model timeline
    """
    model_start = config.model_start_date
    is_btr = config.asset_type == "btr"

    max_end_idx = 0

    for phase in config.phases:
        t = phase.timing
        c = phase.costs  # not used here but available

        sales_start_idx = month_index(t.sales_start_date, model_start)

        # Pre-sale period: analytically derived so absorption is uniform
        presale_pct = t.presale_pct_required
        dur = t.construction_duration_mo
        if presale_pct <= 0.0:
            pre_sale_months = 0
        elif presale_pct >= 1.0:
            # Edge case: 100% presale required — use construction duration as floor
            pre_sale_months = dur
        else:
            pre_sale_months = math.ceil(presale_pct / (1.0 - presale_pct) * dur)

        construction_start_idx = sales_start_idx + pre_sale_months
        construction_end_idx   = construction_start_idx + dur

        if is_btr:
            stab_months = t.months_to_stabilization
            hold_months = math.ceil(t.hold_period_years * 12)
            last_idx = construction_end_idx + stab_months + hold_months
        else:
            last_idx = construction_end_idx + t.gap_to_closing_mo

        max_end_idx = max(max_end_idx, last_idx)

    # Add 3-month buffer after the final cash flow
    return max_end_idx + 3


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    import os
    # Allow imports from backend/ when run directly
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

    from api.schemas.project import ProjectConfig

    SEP = "=" * 60

    # ── Test 1: months_between ────────────────────────────────────────────────
    print(SEP)
    print("TEST 1: months_between")
    print(SEP)

    cases = [
        (date(2025, 1, 1),  date(2025, 3, 1),   2),
        (date(2025, 3, 1),  date(2025, 1, 1),  -2),
        (date(2025, 1, 1),  date(2025, 1, 1),   0),
        (date(2025, 1, 1),  date(2026, 1, 1),  12),
        (date(2024, 11, 1), date(2025, 2, 1),   3),
        (date(2025, 1, 15), date(2025, 3, 20),  2),  # day ignored
    ]
    for d1, d2, expected in cases:
        result = months_between(d1, d2)
        status = "PASS" if result == expected else f"FAIL (got {result})"
        print(f"  {d1} -> {d2}:  {result:>3}  (expected {expected:>3})  {status}")
    print()
    for d1, d2, expected in cases:
        assert months_between(d1, d2) == expected

    # ── Test 2: add_months ────────────────────────────────────────────────────
    print(SEP)
    print("TEST 2: add_months")
    print(SEP)

    add_cases = [
        (date(2025, 1, 1),   24, date(2027, 1, 1)),   # spec test case
        (date(2025, 1, 1),    0, date(2025, 1, 1)),   # zero
        (date(2025, 1, 1),   -1, date(2024, 12, 1)),  # negative, year boundary
        (date(2025, 1, 1),    1, date(2025, 2, 1)),
        (date(2025, 11, 1),   3, date(2026, 2, 1)),   # year rollover
        (date(2025, 1, 31),   1, date(2025, 2, 28)),  # day clamped (2025 not leap)
        (date(2024, 1, 31),   1, date(2024, 2, 29)),  # day clamped (2024 IS leap)
        (date(2025, 3, 31),  -1, date(2025, 2, 28)),  # backwards + clamp
    ]
    for d, n, expected in add_cases:
        result = add_months(d, n)
        status = "PASS" if result == expected else f"FAIL (got {result})"
        print(f"  add_months({d}, {n:>3}) = {result}  (expected {expected})  {status}")
    print()
    for d, n, expected in add_cases:
        assert add_months(d, n) == expected

    # ── Test 3: month_index ───────────────────────────────────────────────────
    print(SEP)
    print("TEST 3: month_index")
    print(SEP)

    model_start = date(2025, 1, 1)
    idx_cases = [
        (date(2025, 3, 1),  model_start,  2),   # spec test case
        (date(2025, 1, 1),  model_start,  0),   # same month
        (date(2024, 12, 1), model_start, -1),   # before start
        (date(2027, 1, 1),  model_start, 24),   # 2 years out
        (date(2025, 6, 1),  model_start,  5),
    ]
    for d, start, expected in idx_cases:
        result = month_index(d, start)
        status = "PASS" if result == expected else f"FAIL (got {result})"
        print(f"  month_index({d}, {start}) = {result:>3}  (expected {expected:>3})  {status}")
    print()
    for d, start, expected in idx_cases:
        assert month_index(d, start) == expected

    # ── Test 4: generate_month_labels ─────────────────────────────────────────
    print(SEP)
    print("TEST 4: generate_month_labels")
    print(SEP)

    labels_3 = generate_month_labels(date(2025, 1, 1), 3)
    print(f"  3 labels from Jan-2025:  {labels_3}")
    assert labels_3 == ["Jan-25", "Feb-25", "Mar-25"], f"Got {labels_3}"
    print("  PASS: spec test case")

    # Year rollover
    labels_rollover = generate_month_labels(date(2025, 11, 1), 4)
    print(f"  4 labels from Nov-2025:  {labels_rollover}")
    assert labels_rollover == ["Nov-25", "Dec-25", "Jan-26", "Feb-26"], \
        f"Got {labels_rollover}"
    print("  PASS: year rollover")

    # 2-digit year formatting (year 2100 → "00", year 2099 → "99")
    labels_2099 = generate_month_labels(date(2099, 12, 1), 2)
    print(f"  2 labels from Dec-2099:  {labels_2099}")
    assert labels_2099 == ["Dec-99", "Jan-00"], f"Got {labels_2099}"
    print("  PASS: century boundary (Dec-99, Jan-00)")

    print()

    # ── Test 5: total_model_months ────────────────────────────────────────────
    print(SEP)
    print("TEST 5: total_model_months — default ProjectConfig (Austin Condo)")
    print(SEP)

    config = ProjectConfig()
    total = total_model_months(config)

    # Manually verify the expected timeline for the Austin template:
    #   model_start    = 2026-03-01
    #   land_close     = 2026-03-01   (idx 0)
    #   sales_start    = 2026-05-01   (idx 2)
    #   presale_pct    = 0.70, construction_duration = 24
    #   pre_sale_months = ceil(0.70 / 0.30 * 24) = ceil(56.0) = 56
    #   construction_start_idx = 2 + 56 = 58
    #   construction_end_idx   = 58 + 24 = 82
    #   final_closing_idx      = 82 + 3 = 85
    #   total = 85 + 3 (buffer) = 88 months

    phase = config.phases[0]
    t = phase.timing
    presale_pct = t.presale_pct_required
    dur = t.construction_duration_mo
    pre_sale_months = math.ceil(presale_pct / (1.0 - presale_pct) * dur)
    sales_start_idx = month_index(t.sales_start_date, config.model_start_date)
    const_start = sales_start_idx + pre_sale_months
    const_end   = const_start + dur
    final_idx   = const_end + t.gap_to_closing_mo
    expected_total = final_idx + 3

    print(f"  model_start_date      = {config.model_start_date}")
    print(f"  sales_start_date      = {t.sales_start_date}  (idx {sales_start_idx})")
    print(f"  presale_pct           = {presale_pct:.0%}")
    print(f"  construction_duration = {dur} months")
    print(f"  pre_sale_months       = {pre_sale_months}")
    print(f"  construction_start_idx= {const_start}  ({add_months(config.model_start_date, const_start)})")
    print(f"  construction_end_idx  = {const_end}   ({add_months(config.model_start_date, const_end)})")
    print(f"  final_closing_idx     = {final_idx}   ({add_months(config.model_start_date, final_idx)})")
    print(f"  total_model_months    = {total}  (expected {expected_total})")
    assert total == expected_total, f"Expected {expected_total}, got {total}"
    print("  PASS")

    print()
    print(SEP)
    print("All tests passed.")
    print(SEP)
