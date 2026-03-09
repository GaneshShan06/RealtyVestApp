"""
excel_engine.layers.layer1_unlevered
=====================================
Layer 1: Unlevered return metrics derived from Layer 0 UFCF array.

Public function:
    calculate_layer1(ufcf, total_revenue, total_cost) -> dict

Returns scalar metrics:
    unlevered_irr   -- annual IRR of the UFCF array (or None)
    equity_multiple -- sum(positive UFCF) / abs(sum(negative UFCF)) (or None)
    net_profit      -- sum of all UFCF values
    profit_margin   -- net_profit / total_revenue (or None)

Notes:
    - IRR is annualised from monthly cash flows: (1 + monthly_irr)^12 - 1
    - net_profit = sum(ufcf) == total_revenue - total_cost (algebraic identity)
    - equity_multiple and profit_margin return None on degenerate inputs
"""

from __future__ import annotations

import os
import sys

_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from excel_engine.utils.irr import calculate_irr, equity_multiple  # noqa: E402


# ──────────────────────────────────────────────────────────────────────────────
# Public function
# ──────────────────────────────────────────────────────────────────────────────

def calculate_layer1(
    ufcf: list[float],
    total_revenue: float,
    total_cost: float,
) -> dict:
    """
    Compute unlevered return metrics from the Layer 0 UFCF array.

    Parameters
    ----------
    ufcf          : list[float]  Monthly unlevered free cash flows from Layer 0.
                                 Negative = capital outflow, positive = inflow.
    total_revenue : float        Total gross revenue (from Layer 0 scalar).
    total_cost    : float        Total project costs (from Layer 0 scalar).

    Returns
    -------
    dict with keys:
        unlevered_irr   float | None
        equity_multiple float | None
        net_profit      float
        profit_margin   float | None
    """
    net_profit = sum(ufcf)  # algebraic identity: equals total_revenue - total_cost

    profit_margin_val = (net_profit / total_revenue) if total_revenue else None

    return {
        "unlevered_irr":   calculate_irr(ufcf),
        "equity_multiple": equity_multiple(ufcf),
        "net_profit":      net_profit,
        "profit_margin":   profit_margin_val,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from api.schemas.project import ProjectConfig
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.utils.date_utils import total_model_months

    SEP = "=" * 60
    print(SEP)
    print("TEST: Layer 1 -- Austin Condo Template (unlevered returns)")
    print(SEP)

    config = ProjectConfig()
    n      = total_model_months(config)
    l0     = calculate_layer0(config.phases[0], config.model_start_date, n)

    result = calculate_layer1(
        ufcf=l0["ufcf"],
        total_revenue=l0["total_gross_revenue"],
        total_cost=l0["total_costs"],
    )

    print(f"\n  unlevered_irr   = {result['unlevered_irr']:.2%}")
    print(f"  equity_multiple = {result['equity_multiple']:.4f}x")
    print(f"  net_profit      = ${result['net_profit']:,.0f}")
    print(f"  profit_margin   = {result['profit_margin']:.1%}")

    # net_profit from UFCF must match layer 0 scalar
    assert abs(result["net_profit"] - l0["net_profit"]) < 1.0, \
        f"net_profit mismatch: {result['net_profit']:,.0f} vs {l0['net_profit']:,.0f}"
    print("\n  PASS: net_profit == sum(ufcf) == total_revenue - total_cost")

    assert result["unlevered_irr"]   is not None
    assert result["equity_multiple"] is not None
    assert result["profit_margin"]   is not None
    assert 0.05 < result["unlevered_irr"] < 2.00
    assert result["equity_multiple"] > 1.0
    assert result["profit_margin"]   > 0.0
    print("  PASS: all return metrics in plausible ranges")

    print()
    print(SEP)
    print("All Layer 1 tests passed.")
    print(SEP)
