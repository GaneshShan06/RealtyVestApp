"""
excel_engine.layers.layer4_waterfall
=====================================
Layer 4: LP/GP equity waterfall distribution.

Public function:
    calculate_layer4(equity_cash_flows, waterfall_config, lp_pct, gp_pct) -> dict

Waterfall model (aggregate, for-sale / condo):
    Applied ONCE at project wind-up using aggregate positive/negative cash flows.

    Step 1 -- Return of Capital
        LP and GP each receive back exactly what they contributed (pro-rata to equity).

    Step 2 -- Preferred Return
        Accrued on each investor's capital for the full hold period.
        annual:  pref_factor = (1 + rate)^hold_years - 1
        monthly: pref_factor = (1 + rate/12)^hold_months - 1
        LP and GP receive pref pro-rata to their equity contributions.

    Step 3 -- GP Catch-up  (if gp_catchup_enabled)
        GP receives gp_catchup_pct of distributions until GP's cumulative share
        of ALL distributions equals the Tier 1 gp_split (the "promote" level).
        Algebra: pool = (tier1_gp x total_so_far - gp_dist) / (catchup_pct - tier1_gp)

    Steps 4-6 -- Tiered EM splits
        EM hurdle drives band size (for-sale aggregate model; IRR is post-hoc).
        For each tier with em_hurdle: distribute at that tier's lp/gp split
        until LP has received (em_hurdle x lp_invested).
        Final tier (no hurdles): absorbs all residual.

LP/GP monthly cash flow arrays (for IRR):
    Negative months: LP gets lp_pct x CF, GP gets gp_pct x CF.
    Positive months: LP/GP totals weighted by each positive month's share
                     of total positive cash flows.
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

_BACKEND = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from excel_engine.utils.irr import calculate_irr, equity_multiple  # noqa: E402

if TYPE_CHECKING:
    from api.schemas.project import WaterfallConfig


# ──────────────────────────────────────────────────────────────────────────────
# Public function
# ──────────────────────────────────────────────────────────────────────────────

def calculate_layer4(
    equity_cash_flows: list[float],
    waterfall_config: "WaterfallConfig",
    lp_pct: float,
    gp_pct: float,
) -> dict:
    """
    Distributes total project profit through the LP/GP waterfall.

    Parameters
    ----------
    equity_cash_flows : list[float]      Monthly common equity CFs (from Layer 3).
    waterfall_config  : WaterfallConfig  Waterfall rules (pref rate, tiers, etc.)
    lp_pct            : float            LP's fraction of total equity (e.g. 0.90).
    gp_pct            : float            GP's fraction of total equity (e.g. 0.10).

    Returns
    -------
    dict with keys:
        lp_invested         float         LP equity contributed
        gp_invested         float         GP equity contributed
        lp_roc              float         LP return of capital
        gp_roc              float         GP return of capital
        lp_pref             float         LP preferred return paid
        gp_pref             float         GP preferred return paid
        gp_catchup          float         GP's distributions during catch-up step
        tier_distributions  list[dict]    [{tier, lp_share, gp_share}, ...]
        lp_total            float         LP total distributions
        gp_total            float         GP total distributions
        lp_irr              float|None    LP annual IRR
        gp_irr              float|None    GP annual IRR
        lp_em               float|None    LP equity multiple
        gp_em               float|None    GP equity multiple
        lp_cash_flows       list[float]   Monthly LP cash flows (for IRR)
        gp_cash_flows       list[float]   Monthly GP cash flows (for IRR)
    """
    wf = waterfall_config
    cf = equity_cash_flows
    n  = len(cf)

    # ── Aggregate capital analysis ────────────────────────────────────────────
    total_invested    = abs(sum(x for x in cf if x < 0))
    total_distributed = sum(x for x in cf if x > 0)

    lp_invested = lp_pct * total_invested
    gp_invested = gp_pct * total_invested

    # ── Hold period ───────────────────────────────────────────────────────────
    neg_months = [t for t, x in enumerate(cf) if x < 0]
    pos_months = [t for t, x in enumerate(cf) if x > 0]

    first_invest = neg_months[0] if neg_months else 0
    last_dist    = pos_months[-1] if pos_months else n - 1
    hold_months  = max(1, last_dist - first_invest)
    hold_years   = hold_months / 12.0

    # ── Step 1: Return of Capital ─────────────────────────────────────────────
    remaining = total_distributed
    lp_dist   = 0.0
    gp_dist   = 0.0

    if wf.return_of_capital_first and total_invested > 0:
        roc_pool = min(total_invested, remaining)
        lp_roc   = roc_pool * lp_pct
        gp_roc   = roc_pool * gp_pct
        lp_dist  += lp_roc
        gp_dist  += gp_roc
        remaining -= roc_pool
    else:
        lp_roc = 0.0
        gp_roc = 0.0

    # ── Step 2: Preferred Return ──────────────────────────────────────────────
    if wf.preferred_return_compounding == "monthly":
        pref_factor = (1.0 + wf.preferred_return_rate / 12.0) ** hold_months - 1.0
    else:  # annual
        pref_factor = (1.0 + wf.preferred_return_rate) ** hold_years - 1.0

    pref_total = total_invested * pref_factor
    pref_pool  = min(pref_total, remaining)

    lp_pref  = pref_pool * lp_pct
    gp_pref  = pref_pool * gp_pct
    lp_dist  += lp_pref
    gp_dist  += gp_pref
    remaining -= pref_pool

    # ── Step 3: GP Catch-up ────────────────────────────────────────────────────
    lp_catchup_dist = 0.0
    gp_catchup_dist = 0.0

    if wf.gp_catchup_enabled and remaining > 0 and wf.tiers:
        tier1_gp     = wf.tiers[0].gp_split     # target GP% of all distributions
        total_so_far = lp_dist + gp_dist
        denom        = wf.gp_catchup_pct - tier1_gp

        if denom <= 0.0:
            # Catch-up rate <= promote target -- give all remaining to catch-up
            ideal_pool = remaining
        else:
            # Pool that brings GP to exactly tier1_gp share of cumulative distributions
            numerator  = tier1_gp * total_so_far - gp_dist
            ideal_pool = max(0.0, numerator / denom)

        catchup_pool    = min(ideal_pool, remaining)
        gp_catchup_dist = catchup_pool * wf.gp_catchup_pct
        lp_catchup_dist = catchup_pool - gp_catchup_dist

        lp_dist   += lp_catchup_dist
        gp_dist   += gp_catchup_dist
        remaining -= catchup_pool

    # ── Steps 4-6: Tiered EM splits ───────────────────────────────────────────
    tier_distributions: list[dict] = []

    for i, tier in enumerate(wf.tiers):
        if remaining <= 0:
            tier_distributions.append({"tier": i + 1, "lp_share": 0.0, "gp_share": 0.0})
            continue

        if tier.em_hurdle is None and tier.irr_hurdle is None:
            # Residual / catch-all tier -- absorb everything remaining
            lp_tier   = remaining * tier.lp_split
            gp_tier   = remaining * tier.gp_split
            lp_dist  += lp_tier
            gp_dist  += gp_tier
            remaining  = 0.0

        elif tier.em_hurdle is not None:
            # Distribute at this tier's split until LP reaches em_hurdle x lp_invested
            lp_target = tier.em_hurdle * lp_invested
            lp_needed = max(0.0, lp_target - lp_dist)
            if lp_needed <= 0.0:
                tier_distributions.append({"tier": i + 1, "lp_share": 0.0, "gp_share": 0.0})
                continue
            # Pool sized so LP gets exactly lp_needed at tier.lp_split
            pool      = min(lp_needed / tier.lp_split, remaining)
            lp_tier   = pool * tier.lp_split
            gp_tier   = pool * tier.gp_split
            lp_dist  += lp_tier
            gp_dist  += gp_tier
            remaining -= pool

        else:
            # IRR hurdle only (no EM) -- treat as residual in aggregate model (V1)
            lp_tier   = remaining * tier.lp_split
            gp_tier   = remaining * tier.gp_split
            lp_dist  += lp_tier
            gp_dist  += gp_tier
            remaining  = 0.0

        tier_distributions.append({"tier": i + 1, "lp_share": lp_tier, "gp_share": gp_tier})

    # ── Monthly LP/GP cash flow arrays ─────────────────────────────────────────
    # Contributions: proportional on negative months (equity in)
    # Distributions: lp_total / gp_total weighted by each positive month's share
    total_pos = max(total_distributed, 1e-9)   # guard against zero

    lp_cf = [0.0] * n
    gp_cf = [0.0] * n

    for t in range(n):
        x = cf[t]
        if x < 0:
            lp_cf[t] = lp_pct * x    # negative
            gp_cf[t] = gp_pct * x    # negative
        elif x > 0:
            weight   = x / total_pos
            lp_cf[t] = lp_dist * weight
            gp_cf[t] = gp_dist * weight

    # ── Return metrics ─────────────────────────────────────────────────────────
    lp_irr = calculate_irr(lp_cf)
    gp_irr = calculate_irr(gp_cf)
    lp_em  = equity_multiple(lp_cf)
    gp_em  = equity_multiple(gp_cf)

    return {
        # Capital stack
        "lp_invested":        lp_invested,
        "gp_invested":        gp_invested,
        "total_invested":     total_invested,
        "total_distributed":  total_distributed,
        # Hold period
        "hold_months":        hold_months,
        "hold_years":         hold_years,
        # Waterfall step breakdown
        "lp_roc":             lp_roc,
        "gp_roc":             gp_roc,
        "lp_pref":            lp_pref,
        "gp_pref":            gp_pref,
        "pref_total":         pref_total,
        "lp_catchup":         lp_catchup_dist,
        "gp_catchup":         gp_catchup_dist,
        "tier_distributions": tier_distributions,
        # Totals
        "lp_total":           lp_dist,
        "gp_total":           gp_dist,
        # Monthly arrays
        "lp_cash_flows":      lp_cf,
        "gp_cash_flows":      gp_cf,
        # Return metrics
        "lp_irr":             lp_irr,
        "gp_irr":             gp_irr,
        "lp_em":              lp_em,
        "gp_em":              gp_em,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from api.schemas.project import ProjectConfig
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.utils.date_utils import total_model_months

    SEP = "=" * 60
    print(SEP)
    print("TEST: Layer 4 -- LP/GP Waterfall (Austin Condo Template)")
    print(SEP)

    config = ProjectConfig()
    n      = total_model_months(config)
    phase  = config.phases[0]
    wf     = config.waterfall

    l0     = calculate_layer0(phase, config.model_start_date, n)
    l2     = calculate_layer2(l0, phase, config.model_start_date, n)
    l3     = calculate_layer3(l2["levered_free_cash_flow"], phase, config.model_start_date, n)
    result = calculate_layer4(
        l3["common_lfcf"],
        wf,
        wf.lp_equity_pct,
        wf.gp_equity_pct,
    )

    # ── Print step-by-step detail ─────────────────────────────────────────────
    print(f"\n  {'-'*50}")
    print(f"  CAPITAL STACK")
    print(f"  {'-'*50}")
    print(f"  Total equity invested        = ${result['total_invested']:>14,.0f}")
    print(f"  LP invested  ({wf.lp_equity_pct:.0%})            = ${result['lp_invested']:>14,.0f}")
    print(f"  GP invested  ({wf.gp_equity_pct:.0%})            = ${result['gp_invested']:>14,.0f}")
    print(f"  Total positive cash flows    = ${result['total_distributed']:>14,.0f}")
    print(f"  Hold period                  = {result['hold_years']:.1f} yrs ({result['hold_months']} months)")

    print(f"\n  {'-'*50}")
    print(f"  TOTAL PROFIT AVAILABLE FOR WATERFALL")
    print(f"  {'-'*50}")
    profit_available = result["total_distributed"] - result["total_invested"]
    print(f"  Gross distributions          = ${result['total_distributed']:>14,.0f}")
    print(f"  Less: Return of Capital      = ${result['total_invested']:>14,.0f}")
    print(f"  Net profit for distribution  = ${profit_available:>14,.0f}")

    print(f"\n  {'-'*50}")
    print(f"  WATERFALL STEP-BY-STEP")
    print(f"  {'-'*50}")
    print(f"  Step 1 -- Return of Capital")
    print(f"    LP ROC                     = ${result['lp_roc']:>14,.0f}")
    print(f"    GP ROC                     = ${result['gp_roc']:>14,.0f}")
    print(f"    Subtotal                   = ${result['lp_roc'] + result['gp_roc']:>14,.0f}")
    print(f"\n  Step 2 -- Preferred Return ({wf.preferred_return_rate:.0%}/yr {wf.preferred_return_compounding})")
    print(f"    Pref accrued (total)       = ${result['pref_total']:>14,.0f}")
    print(f"    LP pref                    = ${result['lp_pref']:>14,.0f}")
    print(f"    GP pref                    = ${result['gp_pref']:>14,.0f}")
    if wf.gp_catchup_enabled:
        print(f"\n  Step 3 -- GP Catch-up ({wf.gp_catchup_pct:.0%} to GP, target = Tier 1 GP {wf.tiers[0].gp_split:.0%})")
        print(f"    LP share (catch-up)        = ${result['lp_catchup']:>14,.0f}")
        print(f"    GP catch-up                = ${result['gp_catchup']:>14,.0f}")
        print(f"    Pool total                 = ${result['lp_catchup'] + result['gp_catchup']:>14,.0f}")
    for td in result["tier_distributions"]:
        tier_obj = wf.tiers[td["tier"] - 1]
        hurdle_str = (
            f"EM<={tier_obj.em_hurdle}x"  if tier_obj.em_hurdle else
            f"IRR<={tier_obj.irr_hurdle:.0%}" if tier_obj.irr_hurdle else
            "residual"
        )
        print(f"\n  Step {3 + td['tier']} -- Tier {td['tier']} "
              f"({hurdle_str}, {tier_obj.lp_split:.0%}/{tier_obj.gp_split:.0%})")
        print(f"    LP share                   = ${td['lp_share']:>14,.0f}")
        print(f"    GP share                   = ${td['gp_share']:>14,.0f}")

    print(f"\n  {'-'*50}")
    print(f"  TOTALS")
    print(f"  {'-'*50}")
    print(f"  LP total distributions       = ${result['lp_total']:>14,.0f}")
    print(f"  GP total distributions       = ${result['gp_total']:>14,.0f}")
    print(f"  Combined                     = ${result['lp_total'] + result['gp_total']:>14,.0f}")
    print(f"  Check vs gross distributions = ${result['total_distributed']:>14,.0f}")

    print(f"\n  {'-'*50}")
    print(f"  RETURN METRICS")
    print(f"  {'-'*50}")
    if result["lp_irr"]:
        print(f"  LP IRR                       = {result['lp_irr']:.2%}")
    if result["gp_irr"]:
        print(f"  GP IRR                       = {result['gp_irr']:.2%}")
    if result["lp_em"]:
        print(f"  LP Equity Multiple           = {result['lp_em']:.3f}x")
    if result["gp_em"]:
        print(f"  GP Equity Multiple           = {result['gp_em']:.3f}x")

    # ── Assertions ────────────────────────────────────────────────────────────
    print(f"\n  {'-'*50}")
    print(f"  ASSERTIONS")
    print(f"  {'-'*50}")

    # LP + GP must account for all distributed cash
    total_check = result["lp_total"] + result["gp_total"]
    assert abs(total_check - result["total_distributed"]) < 1.0, \
        f"LP+GP total ({total_check:,.0f}) != gross distributions ({result['total_distributed']:,.0f})"
    print("  PASS: LP total + GP total == gross distributions")

    # LP received more than just ROC + pref (project is profitable)
    lp_above_roc_pref = result["lp_total"] - result["lp_roc"] - result["lp_pref"]
    assert lp_above_roc_pref > 0, \
        f"LP should receive profit above ROC+pref; got {lp_above_roc_pref:,.0f}"
    print(f"  PASS: LP receives ${lp_above_roc_pref:,.0f} above ROC + preferred return")

    # GP's promote: GP total > GP pro-rata share of total distributions
    gp_pro_rata = result["total_distributed"] * wf.gp_equity_pct
    assert result["gp_total"] > gp_pro_rata, \
        (f"GP promote: GP dist ({result['gp_total']:,.0f}) "
         f"should exceed pro-rata ({gp_pro_rata:,.0f})")
    print(f"  PASS: GP total (${result['gp_total']:,.0f}) > pro-rata (${gp_pro_rata:,.0f}) -- promote working")

    # LP IRR must be positive
    assert result["lp_irr"] is not None and result["lp_irr"] > 0, "LP IRR must be positive"
    print(f"  PASS: LP IRR = {result['lp_irr']:.2%} (positive)")

    # GP IRR > LP IRR (leverage + promote)
    if result["gp_irr"] is not None:
        assert result["gp_irr"] > result["lp_irr"], \
            (f"GP IRR ({result['gp_irr']:.2%}) should exceed LP IRR ({result['lp_irr']:.2%})")
        print(f"  PASS: GP IRR ({result['gp_irr']:.2%}) > LP IRR ({result['lp_irr']:.2%})")

    # GP catch-up verification: after catchup, GP's cumulative share ~= Tier 1 GP split
    post_catchup_gp_dist  = result["gp_roc"] + result["gp_pref"] + result["gp_catchup"]
    post_catchup_total    = result["lp_roc"] + result["lp_pref"] + result["lp_catchup"] \
                          + result["gp_roc"] + result["gp_pref"] + result["gp_catchup"]
    if post_catchup_total > 0:
        gp_share_after_catchup = post_catchup_gp_dist / post_catchup_total
        assert abs(gp_share_after_catchup - wf.tiers[0].gp_split) < 0.005, \
            (f"GP share after catchup ({gp_share_after_catchup:.2%}) "
             f"should equal Tier 1 GP split ({wf.tiers[0].gp_split:.2%})")
        print(f"  PASS: GP share after catchup = {gp_share_after_catchup:.2%} "
              f"~= Tier 1 target {wf.tiers[0].gp_split:.2%}")

    print()
    print(SEP)
    print("All Layer 4 tests passed.")
    print(SEP)
