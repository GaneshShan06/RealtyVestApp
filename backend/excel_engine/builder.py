"""
excel_engine.builder
====================
Main orchestrator for Excel workbook generation.

Public functions:
    build_model(config)   -> BytesIO   (full Excel file)
    preview_model(config) -> dict      (key metrics only, no Excel generation)

Orchestration steps in build_model():
    1.  Validate config (Pydantic)
    2.  Determine model timeline: total_months, model_start_date
    3.  For each active phase:
        a. Layer 0 — unlevered project cash flows
        b. Layer 1 — unlevered return metrics
        c. Layer 2 — senior debt cash flows
        d. Layer 3 — mezzanine / preferred equity (pass-through if disabled)
    4.  Layer 4 — aggregate LP/GP waterfall distributions
    5.  Compute sensitivity grid (5×5, ~25 model re-runs)
    6.  Build workbook tabs in role-determined order
    7.  Return workbook as BytesIO

Role → tab set matrix (aligned with docs/USER_ROLES.md — built tabs only):
    developer  : all tabs (Cover, Dashboard, Config, Phase(s), Consolidated,
                           Waterfall, Sensitivity, Outputs)
    lender     : Cover, Config*, Consolidated*, Sensitivity
    mezz       : Cover, Config*, Consolidated*, Waterfall, Sensitivity
    lp         : Cover, Waterfall, Sensitivity
    underwriter: Cover, Config*

    * Config and Consolidated serve as proxies for Capital Stack / Project Summary
      until those dedicated tabs are built in a future sprint.
      Per USER_ROLES.md: Dashboard, Phase tabs, and Outputs are developer-only.
"""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

from openpyxl import Workbook

if TYPE_CHECKING:
    from api.schemas.project import ProjectConfig


# ── Role → tab visibility ─────────────────────────────────────────────────────
# Internal key → Excel sheet name (built tabs only).
# Keys prefixed with "phase" expand to one tab per active phase at build time.
# Tabs marked with a comment are proxies for spec tabs not yet built.
_ROLE_TABS: dict[str, list[str]] = {
    # Full detail — developer/sponsor gets every built tab
    "developer":   ["cover", "dashboard", "config", "phase", "consolidated",
                    "waterfall", "sensitivity", "outputs"],

    # Lender — loan detail focus; no waterfall, no phase breakdowns
    # proxy: config ≈ Capital Stack,  consolidated ≈ Project Summary + Loan detail
    "lender":      ["cover", "config", "consolidated", "sensitivity"],

    # Mezz — capital stack + waterfall
    # proxy: config ≈ Capital Stack,  consolidated ≈ Project Summary
    "mezz":        ["cover", "config", "consolidated", "waterfall", "sensitivity"],

    # LP — waterfall + sensitivity only (per USER_ROLES.md: no Config/Consolidated)
    "lp":          ["cover", "waterfall", "sensitivity"],

    # Underwriter — minimal; only Cover + Config (assumptions)
    # proxy: config ≈ Capital Stack + Construction Summary
    "underwriter": ["cover", "config"],
}

# Full tab spec from USER_ROLES.md — maps role → list of (tab_name, status) tuples.
# status: "built" | "proxy:<built_tab>" | "planned"
# Used by get_tabs_for_role() to show both current output and future state.
_FULL_SPEC: dict[str, list[tuple[str, str]]] = {
    "developer": [
        ("Cover",                "built:cover"),
        ("Dashboard",            "built:dashboard"),
        ("Config",               "built:config"),
        ("Phase I–IV",           "built:phase"),       # expands at runtime
        ("Consolidated CF",      "built:consolidated"),
        ("Capital Stack",        "planned"),
        ("Construction Loan",    "planned"),
        ("Debt Service",         "planned"),
        ("Mezz Detail",          "planned"),
        ("Waterfall",            "built:waterfall"),
        ("IRR Bridge",           "planned"),
        ("Sensitivity",          "built:sensitivity"),
        ("Construction Summary", "planned"),
        ("Checks",               "built:outputs"),
    ],
    "lender": [
        ("Cover",             "built:cover"),
        ("Project Summary",   "proxy:consolidated"),
        ("Construction Loan", "planned"),
        ("Debt Service",      "planned"),
        ("Stress Test",       "planned"),
        ("Capital Stack",     "proxy:config"),
        ("Sensitivity",       "built:sensitivity"),
    ],
    "mezz": [
        ("Cover",             "built:cover"),
        ("Project Summary",   "proxy:consolidated"),
        ("Capital Stack",     "proxy:config"),
        ("Mezz Detail",       "planned"),
        ("Coverage Analysis", "planned"),
        ("Stress Test",       "planned"),
        ("Waterfall",         "built:waterfall"),
        ("Sensitivity",       "built:sensitivity"),
    ],
    "lp": [
        ("Cover",         "built:cover"),
        ("LP Summary",    "planned"),
        ("LP Cash Flows", "planned"),
        ("Waterfall",     "built:waterfall"),
        ("IRR Bridge",    "planned"),
        ("Sensitivity",   "built:sensitivity"),
    ],
    "underwriter": [
        ("Cover",                 "built:cover"),
        ("Project Summary",       "planned"),
        ("Capital Stack",         "proxy:config"),
        ("Construction Summary",  "planned"),
        ("Insurable Values",      "planned"),
    ],
}


def get_tabs_for_role(role: str, num_phases: int = 1) -> list[str]:
    """
    Return the ordered list of Excel sheet names that will be generated
    for the given role with the given number of active phases.

    Expands "phase" entries to "Phase 1", "Phase 2", … "Phase N".

    Args:
        role:       One of developer | lender | mezz | lp | underwriter.
        num_phases: Number of active project phases (default 1).

    Returns:
        List of Excel sheet names in build order, e.g.:
        ["Cover", "Dashboard", "Config", "Phase 1", "Consolidated", ...]
    """
    key_to_sheet = {
        "cover":        "Cover",
        "dashboard":    "Dashboard",
        "config":       "Config",
        "consolidated": "Consolidated",
        "waterfall":    "Waterfall",
        "sensitivity":  "Sensitivity",
        "outputs":      "Outputs",
    }

    tabs: list[str] = []
    for key in _ROLE_TABS.get(role, _ROLE_TABS["developer"]):
        if key == "phase":
            tabs.extend(f"Phase {i}" for i in range(1, num_phases + 1))
        else:
            tabs.append(key_to_sheet.get(key, key.title()))
    return tabs


# ── Public: preview_model ─────────────────────────────────────────────────────

def preview_model(config: "ProjectConfig") -> dict:
    """
    Run layers 0–4 and return key metrics (no Excel file generated).
    Must return in < 2 seconds for live UI preview.

    Returns dict with:
        unlevered_irr, levered_irr, lp_irr, gp_irr,
        lp_em, gp_em, net_profit, profit_margin,
        total_units, total_gfa, total_costs,
        peak_debt, total_equity_required, n_months
    """
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer1_unlevered import calculate_layer1
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.utils.date_utils import total_model_months
    from excel_engine.utils.irr import calculate_irr

    n  = total_model_months(config)
    wf = config.waterfall

    # Aggregate across all phases
    agg_ufcf    = [0.0] * n
    agg_lfcf    = [0.0] * n
    total_units = 0
    total_gfa   = 0.0
    total_costs = 0.0
    total_rev   = 0.0
    peak_debt   = 0.0
    total_eq    = 0.0

    last_l3_lfcf = None

    for phase in config.phases:
        l0 = calculate_layer0(phase, config.model_start_date, n)
        l2 = calculate_layer2(l0, phase, config.model_start_date, n)
        l3 = calculate_layer3(l2["levered_free_cash_flow"], phase, config.model_start_date, n)

        for t in range(n):
            agg_ufcf[t] += l0["ufcf"][t]
            agg_lfcf[t] += l3["common_lfcf"][t]

        total_units += sum(um.count for um in phase.unit_mix)
        total_gfa   += l0["total_gfa"]
        total_costs += l0["total_costs"]
        total_rev   += l0["total_gross_revenue"]
        peak_debt   += l2["peak_debt_balance"]
        total_eq    += l2["total_equity_required"]
        last_l3_lfcf = l3["common_lfcf"]

    l4 = calculate_layer4(agg_lfcf, wf, wf.lp_equity_pct, wf.gp_equity_pct)

    u_irr     = calculate_irr(agg_ufcf)
    lev_irr   = calculate_irr(agg_lfcf)
    net_profit = total_rev - total_costs

    return {
        "unlevered_irr":       u_irr,
        "levered_irr":         lev_irr,
        "lp_irr":              l4["lp_irr"],
        "gp_irr":              l4["gp_irr"],
        "lp_em":               l4["lp_em"],
        "gp_em":               l4["gp_em"],
        "net_profit":          net_profit,
        "profit_margin":       net_profit / total_rev if total_rev else 0.0,
        "total_units":         total_units,
        "total_gfa":           total_gfa,
        "total_costs":         total_costs,
        "total_gross_revenue": total_rev,
        "peak_debt":           peak_debt,
        "total_equity_required": total_eq,
        "n_months":            n,
    }


# ── Public: build_model ───────────────────────────────────────────────────────

def build_model(config: "ProjectConfig") -> io.BytesIO:
    """
    Generate the complete Excel financial model for the given config.

    Returns a BytesIO object containing the .xlsx binary.
    """
    from excel_engine.formatting.styles import register_styles
    from excel_engine.layers.layer0_project import calculate_layer0
    from excel_engine.layers.layer1_unlevered import calculate_layer1
    from excel_engine.layers.layer2_senior_debt import calculate_layer2
    from excel_engine.layers.layer3_mezz import calculate_layer3
    from excel_engine.layers.layer4_waterfall import calculate_layer4
    from excel_engine.tabs.tab_cover import build_cover_tab
    from excel_engine.tabs.tab_config import build_config_tab
    from excel_engine.tabs.tab_dashboard import build_dashboard_tab
    from excel_engine.tabs.tab_phase import build_phase_tab
    from excel_engine.tabs.tab_consolidated import build_consolidated_tab
    from excel_engine.tabs.tab_waterfall import build_waterfall_tab
    from excel_engine.tabs.tab_sensitivity import (
        build_sensitivity_tab, compute_sensitivity_grid,
    )
    from excel_engine.tabs.tab_outputs import build_outputs_tab
    from excel_engine.utils.date_utils import total_model_months

    # ── Setup ─────────────────────────────────────────────────────────────────
    n   = total_model_months(config)
    wf  = config.waterfall
    wb  = Workbook()
    register_styles(wb)
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    role = getattr(config, "user_role", "developer")
    tab_set = set(_ROLE_TABS.get(role, _ROLE_TABS["developer"]))

    # ── Run all layers ────────────────────────────────────────────────────────
    phase_results: list[dict] = []
    agg_lfcf = [0.0] * n

    for phase in config.phases:
        l0 = calculate_layer0(phase, config.model_start_date, n)
        l1 = calculate_layer1(l0["ufcf"], l0["total_gross_revenue"], l0["total_costs"])
        l2 = calculate_layer2(l0, phase, config.model_start_date, n)
        l3 = calculate_layer3(l2["levered_free_cash_flow"], phase,
                              config.model_start_date, n)

        for t in range(n):
            agg_lfcf[t] += l3["common_lfcf"][t]

        phase_results.append({
            "phase_num": phase.phase_num,
            "l0": l0,
            "l1": l1,
            "l2": l2,
            "l3": l3,
        })

    l4 = calculate_layer4(agg_lfcf, wf, wf.lp_equity_pct, wf.gp_equity_pct)

    # Shared results dict (dashboard + outputs use this structure)
    results = {
        "phase_results":  phase_results,
        "l4":             l4,
        "n_months":       n,
        "model_start_date": config.model_start_date,
    }

    # ── Build tabs in order ───────────────────────────────────────────────────
    # Note: Dashboard is built AFTER all other tabs so its cross-sheet formulas
    # reference cells that already exist.  The tab is inserted at position 1
    # (after Cover) inside build_dashboard_tab itself.

    # 1. Cover (always first)
    build_cover_tab(wb, config)

    # 2. Config (assumptions)
    if "config" in tab_set:
        build_config_tab(wb, config)

    # 3. Phase tabs (one per active phase)
    # Also built as a temporary dependency for Consolidated even when not in tab_set,
    # since build_consolidated_tab reads Phase worksheet structure directly.
    need_phase_tabs = "phase" in tab_set or "consolidated" in tab_set
    if need_phase_tabs:
        for pr in phase_results:
            build_phase_tab(
                wb,
                config.phases[pr["phase_num"] - 1],
                pr["l0"],
                pr["l2"],
                pr["l3"],
                config.model_start_date,
                n,
                phase_num=pr["phase_num"],
            )

    # 4. Consolidated (requires Phase tabs to already exist)
    if "consolidated" in tab_set:
        all_phase_data = [{"phase_num": pr["phase_num"]} for pr in phase_results]
        build_consolidated_tab(wb, config, all_phase_data, n)

    # Remove Phase tabs if they were only built as a dependency for Consolidated
    if "consolidated" in tab_set and "phase" not in tab_set:
        for pr in phase_results:
            ws_name = f"Phase {pr['phase_num']}"
            if ws_name in wb.sheetnames:
                del wb[ws_name]

    # 5. Waterfall
    if "waterfall" in tab_set:
        build_waterfall_tab(wb, config, l4)

    # 6. Sensitivity (compute grid then build tab)
    if "sensitivity" in tab_set:
        grid_data = compute_sensitivity_grid(config)
        build_sensitivity_tab(wb, config, grid_data)

    # 7. Outputs / Checks
    if "outputs" in tab_set:
        build_outputs_tab(wb, config, results)

    # 8. Dashboard — built last so cross-sheet formulas reference valid tabs.
    #    Tab is inserted at position 1 (after Cover) inside build_dashboard_tab.
    if "dashboard" in tab_set:
        build_dashboard_tab(wb, config, results)

    # ── Serialize to BytesIO ──────────────────────────────────────────────────
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream


# ── Self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), "..")))

    from api.schemas.project import ProjectConfig

    print("Building full model (developer role, Austin Condo Template)...")
    config = ProjectConfig()

    stream = build_model(config)
    data   = stream.read()
    assert len(data) > 10_000, f"File too small ({len(data)} bytes)"

    # Save to disk for manual inspection
    out_path = os.path.join(os.path.dirname(__file__), "..", "test_full_model.xlsx")
    with open(out_path, "wb") as f:
        f.write(data)
    print(f"Saved: {out_path}  ({len(data):,} bytes)")

    # Reload and verify sheets
    from openpyxl import load_workbook
    stream.seek(0)
    wb_check = load_workbook(stream)
    sheets = wb_check.sheetnames
    print(f"Sheets ({len(sheets)}): {sheets}")

    expected_tabs = ["Cover", "Dashboard", "Config", "Phase 1",
                     "Consolidated", "Waterfall", "Sensitivity", "Outputs"]
    for tab in expected_tabs:
        assert tab in sheets, f"Missing tab: {tab}"
    print(f"  All {len(expected_tabs)} expected tabs present")

    # Verify preview_model() returns sane metrics
    print("\nRunning preview_model()...")
    metrics = preview_model(config)
    assert metrics["unlevered_irr"] is not None and metrics["unlevered_irr"] > 0
    assert metrics["lp_irr"]        is not None and metrics["lp_irr"] > 0
    assert metrics["net_profit"]    > 0
    assert metrics["total_units"]   == 100
    print(f"  Unlevered IRR:  {metrics['unlevered_irr']:.1%}")
    print(f"  Levered IRR:    {metrics['levered_irr']:.1%}")
    print(f"  LP IRR:         {metrics['lp_irr']:.1%}")
    print(f"  Net Profit:     ${metrics['net_profit']:,.0f}")
    print(f"  Total Units:    {metrics['total_units']}")
    print(f"  n_months:       {metrics['n_months']}")
    print("\n  ALL ASSERTIONS PASSED")
    print("  build_model() + preview_model() both succeed.")
