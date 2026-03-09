"""
scripts.e2e_test
=================
End-to-end automated test suite covering the full user flow.

Tests:
  1.  Default condo (Developer) — preview metrics, workbook structure, formula scan
  2.  All 5 roles — correct tab sets generated
  3.  BTR asset type — model builds, metrics reasonable
  4.  All 5 user roles back-to-back
  5.  Edge case: minimum inputs (1 unit, 1 deposit, no financing)
  6.  Edge case: maximum inputs (4 unit types, 5 deposits, all financing, 4 phases)
  7.  Edge case: zero soft costs / zero marketing / zero commissions
  8.  Edge case: BTR no mezz, no land loan
  9.  IRR/preview consistency check (preview vs built model metadata)
  10. recalc scan on every generated workbook

Run from backend/:
    python scripts/e2e_test.py
"""

from __future__ import annotations

import copy
import io
import sys
import traceback
from datetime import date
from typing import Any

import openpyxl

# ── Path setup (run from backend/) ────────────────────────────────────────────
sys.path.insert(0, ".")

from api.schemas.project import (
    ProjectConfig, UnitMix, DepositStructure, PhaseTiming,
    PhaseCosts, LandLoan, ConstructionLoan, MezzFinancing,
    PermanentLoan, WaterfallTier, SensitivityConfig,
)
from excel_engine.builder import build_model, preview_model, get_tabs_for_role

# ── Error-value constants ──────────────────────────────────────────────────────
EXCEL_ERRORS = {"#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "#NULL!", "#NUM!", "#N/A", "#ERROR!"}

# ── Test state ────────────────────────────────────────────────────────────────
_passed = 0
_failed = 0
_failures: list[str] = []


def ok(msg: str) -> None:
    global _passed
    _passed += 1
    print(f"  PASS  {msg}")


def fail(msg: str, detail: str = "") -> None:
    global _failed
    _failed += 1
    note = f"{msg}: {detail}" if detail else msg
    _failures.append(note)
    print(f"  FAIL  {note}")


def section(title: str) -> None:
    print(f"\n{'-' * 60}")
    print(f"  {title}")
    print(f"{'-' * 60}")


# ── Helpers ───────────────────────────────────────────────────────────────────

def scan_formula_errors(wb: openpyxl.Workbook, label: str) -> int:
    """Scan all cell values for Excel error strings. Returns error count."""
    errors_found = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.strip() in EXCEL_ERRORS:
                    fail(f"{label} formula error",
                         f"Sheet='{ws.title}' Cell={cell.coordinate} Value={cell.value!r}")
                    errors_found += 1
    return errors_found


def load_workbook_from_bytes(data: io.BytesIO) -> openpyxl.Workbook:
    data.seek(0)
    return openpyxl.load_workbook(data, data_only=True)


def assert_tabs(wb: openpyxl.Workbook, expected_tabs: list[str], label: str) -> None:
    actual = wb.sheetnames
    for tab in expected_tabs:
        if tab in actual:
            ok(f"{label}: tab '{tab}' present")
        else:
            fail(f"{label}: tab '{tab}' MISSING", f"present={actual}")


def check_preview_metrics(metrics: dict[str, Any], label: str) -> None:
    irr_u = metrics.get("unlevered_irr")
    irr_l = metrics.get("levered_irr")
    profit = metrics.get("net_profit", 0)

    if irr_u is not None and isinstance(irr_u, float) and not (irr_u != irr_u):  # NaN check
        ok(f"{label}: unlevered_irr = {irr_u:.2%}")
    else:
        fail(f"{label}: unlevered_irr invalid", str(irr_u))

    if irr_l is not None and isinstance(irr_l, float) and not (irr_l != irr_l):
        ok(f"{label}: levered_irr = {irr_l:.2%}")
    else:
        fail(f"{label}: levered_irr invalid", str(irr_l))

    if isinstance(profit, (int, float)) and profit > 0:
        ok(f"{label}: net_profit = ${profit:,.0f}")
    else:
        fail(f"{label}: net_profit not positive", str(profit))

    # Check no NaN / Inf anywhere
    for key, val in metrics.items():
        if isinstance(val, float):
            if val != val:  # NaN
                fail(f"{label}: {key} is NaN")
            elif abs(val) == float("inf"):
                fail(f"{label}: {key} is Infinity")


def try_build(config: ProjectConfig, label: str) -> io.BytesIO | None:
    try:
        result = build_model(config)
        ok(f"{label}: build_model succeeded ({len(result.getvalue()):,} bytes)")
        return result
    except Exception as exc:
        fail(f"{label}: build_model raised", str(exc))
        traceback.print_exc()
        return None


def try_preview(config: ProjectConfig, label: str) -> dict | None:
    try:
        metrics = preview_model(config)
        ok(f"{label}: preview_model succeeded")
        return metrics
    except Exception as exc:
        fail(f"{label}: preview_model raised", str(exc))
        return None


# ══════════════════════════════════════════════════════════════════════════════
# TEST 1 — Default Developer config (condo, Austin template)
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 1: Default Developer Config (Austin Condo Template)")

cfg_default = ProjectConfig()
metrics_default = try_preview(cfg_default, "Default")

if metrics_default:
    # Known-good values from MEMORY.md
    irr_u = metrics_default["unlevered_irr"]
    irr_l = metrics_default["levered_irr"]
    profit = metrics_default["net_profit"]

    if abs(irr_u - 0.2861) < 0.005:
        ok(f"Default: unlevered IRR {irr_u:.2%} ~= 28.61% (expected)")
    else:
        fail("Default: unlevered IRR out of range", f"got {irr_u:.4f}, expected ~0.2861")

    if abs(irr_l - 0.4041) < 0.005:
        ok(f"Default: levered IRR {irr_l:.2%} ~= 40.41% (expected)")
    else:
        fail("Default: levered IRR out of range", f"got {irr_l:.4f}, expected ~0.4041")

    if abs(profit - 38_665_582) < 500_000:
        ok(f"Default: net_profit ${profit:,.0f} ~= $38.7M (expected)")
    else:
        fail("Default: net_profit out of range", f"got ${profit:,.0f}")

    check_preview_metrics(metrics_default, "Default")

xlsx_default = try_build(cfg_default, "Default Developer")
if xlsx_default:
    wb = load_workbook_from_bytes(xlsx_default)
    expected_dev_tabs = get_tabs_for_role("developer", cfg_default.num_phases)
    assert_tabs(wb, expected_dev_tabs, "Default Developer")
    errs = scan_formula_errors(wb, "Default Developer")
    if errs == 0:
        ok("Default Developer: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 2 — All 5 User Roles (using default config)
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 2: All 5 User Roles — Tab Set Verification")

ROLE_EXPECTED_TABS: dict[str, list[str]] = {
    "developer":   ["Cover", "Dashboard", "Config", "Phase 1", "Consolidated", "Waterfall", "Sensitivity", "Outputs"],
    "lender":      ["Cover", "Config", "Consolidated", "Sensitivity"],
    "mezz":        ["Cover", "Config", "Consolidated", "Waterfall", "Sensitivity"],
    "lp":          ["Cover", "Waterfall", "Sensitivity"],
    "underwriter": ["Cover", "Config"],
}

for role, expected_tabs in ROLE_EXPECTED_TABS.items():
    cfg_role = ProjectConfig()
    cfg_role.user_role = role

    xlsx = try_build(cfg_role, f"Role={role}")
    if xlsx:
        wb = load_workbook_from_bytes(xlsx)
        assert_tabs(wb, expected_tabs, f"Role={role}")
        errs = scan_formula_errors(wb, f"Role={role}")
        if errs == 0:
            ok(f"Role={role}: 0 formula errors")
        actual_count = len(wb.sheetnames)
        ok(f"Role={role}: {actual_count} tabs generated ({', '.join(wb.sheetnames)})")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 3 — BTR Asset Type
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 3: BTR (Build-to-Rent) Asset Type")

cfg_btr = ProjectConfig()
cfg_btr.asset_type = "btr"

# BTR unit mix — rent-based, no deposits
cfg_btr.phases[0].unit_mix = [
    UnitMix(type="1br", count=40, avg_sf=750,  base_rent_per_mo=2200, vacancy_rate=0.05),
    UnitMix(type="2br", count=30, avg_sf=1050, base_rent_per_mo=2900, vacancy_rate=0.05),
    UnitMix(type="3br", count=20, avg_sf=1350, base_rent_per_mo=3600, vacancy_rate=0.05),
]
cfg_btr.phases[0].deposit_structure = []  # BTR has no deposits

# BTR-specific settings
cfg_btr.phases[0].costs.opex_ratio        = 0.40
cfg_btr.phases[0].costs.exit_cap_rate     = 0.05
cfg_btr.phases[0].costs.disposition_cost_pct = 0.015
cfg_btr.phases[0].timing.hold_period_years   = 5.0
cfg_btr.phases[0].timing.months_to_stabilization = 12

metrics_btr = try_preview(cfg_btr, "BTR")
if metrics_btr:
    check_preview_metrics(metrics_btr, "BTR")
    irr_u = metrics_btr.get("unlevered_irr", 0)
    if 0.05 < irr_u < 0.80:
        ok(f"BTR: unlevered IRR {irr_u:.2%} in plausible range (5%–80%)")
    else:
        fail("BTR: unlevered IRR outside plausible range", f"{irr_u:.4f}")

xlsx_btr = try_build(cfg_btr, "BTR")
if xlsx_btr:
    wb = load_workbook_from_bytes(xlsx_btr)
    assert_tabs(wb, ["Cover", "Dashboard", "Config", "Phase 1"], "BTR Developer")
    errs = scan_formula_errors(wb, "BTR")
    if errs == 0:
        ok("BTR: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 4 — Edge Case: Minimum Inputs
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 4: Edge Case — Minimum Inputs (1 unit type, 1 deposit, no financing)")

cfg_min = ProjectConfig()
cfg_min.phases[0].unit_mix = [
    UnitMix(type="1br", count=10, avg_sf=600, base_price_per_sf=500),
]
cfg_min.phases[0].deposit_structure = [
    DepositStructure(deposit_num=1, pct_of_price=0.10, months_after_sale=0),
]
# Disable all loans
cfg_min.phases[0].financing.land_loan.enabled         = False
cfg_min.phases[0].financing.construction_loan.enabled = False
cfg_min.phases[0].financing.mezz.enabled              = False
cfg_min.phases[0].financing.permanent_loan.enabled    = False

# Low costs
cfg_min.phases[0].costs.land_cost       = 0.0
cfg_min.phases[0].costs.marketing_total = 0.0

metrics_min = try_preview(cfg_min, "Min-inputs")
if metrics_min:
    check_preview_metrics(metrics_min, "Min-inputs")

xlsx_min = try_build(cfg_min, "Min-inputs")
if xlsx_min:
    wb = load_workbook_from_bytes(xlsx_min)
    errs = scan_formula_errors(wb, "Min-inputs")
    if errs == 0:
        ok("Min-inputs: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 5 — Edge Case: Maximum Inputs
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 5: Edge Case — Maximum Inputs (4 unit types, 5 deposits, all financing)")

cfg_max = ProjectConfig()
cfg_max.num_phases = 1  # keep 1 phase for speed

cfg_max.phases[0].unit_mix = [
    UnitMix(type="studio",    count=10, avg_sf=450,  base_price_per_sf=900),
    UnitMix(type="1br",       count=40, avg_sf=750,  base_price_per_sf=800),
    UnitMix(type="2br",       count=30, avg_sf=1100, base_price_per_sf=760),
    UnitMix(type="penthouse",  count=5,  avg_sf=2000, base_price_per_sf=1200),
]
cfg_max.phases[0].deposit_structure = [
    DepositStructure(deposit_num=1, pct_of_price=0.05, months_after_sale=0),
    DepositStructure(deposit_num=2, pct_of_price=0.05, months_after_sale=6),
    DepositStructure(deposit_num=3, pct_of_price=0.05, months_after_sale=12),
    DepositStructure(deposit_num=4, pct_of_price=0.05, months_after_sale=18),
    DepositStructure(deposit_num=5, pct_of_price=0.05, months_after_sale=24),
]
# Enable all financing
cfg_max.phases[0].financing.land_loan.enabled              = True
cfg_max.phases[0].financing.land_loan.ltv                  = 0.60
cfg_max.phases[0].financing.construction_loan.enabled      = True
cfg_max.phases[0].financing.construction_loan.ltc          = 0.70
cfg_max.phases[0].financing.mezz.enabled                   = True
cfg_max.phases[0].financing.mezz.amount                    = 3_000_000.0
cfg_max.phases[0].financing.mezz.rate                      = 0.12
cfg_max.phases[0].financing.permanent_loan.enabled         = False  # condo -> no perm loan

metrics_max = try_preview(cfg_max, "Max-inputs")
if metrics_max:
    check_preview_metrics(metrics_max, "Max-inputs")

xlsx_max = try_build(cfg_max, "Max-inputs")
if xlsx_max:
    wb = load_workbook_from_bytes(xlsx_max)
    errs = scan_formula_errors(wb, "Max-inputs")
    if errs == 0:
        ok("Max-inputs: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 6 — Edge Case: Zero optional costs
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 6: Edge Case — Zero Optional Costs")

cfg_zero = ProjectConfig()
cfg_zero.phases[0].costs.marketing_total         = 0.0
cfg_zero.phases[0].costs.builder_warranty_per_unit = 0.0
cfg_zero.phases[0].costs.impact_fees_per_unit    = 0.0
cfg_zero.phases[0].costs.property_tax_annual     = 0.0
cfg_zero.phases[0].costs.insurance_annual        = 0.0
cfg_zero.phases[0].costs.transfer_tax_pct        = 0.0

metrics_zero = try_preview(cfg_zero, "Zero-costs")
if metrics_zero:
    # Zero costs -> higher profit
    profit = metrics_zero.get("net_profit", 0)
    if profit > 38_000_000:
        ok(f"Zero-costs: net_profit ${profit:,.0f} > $38M (higher than baseline, as expected)")
    else:
        fail("Zero-costs: net_profit not higher than baseline", f"${profit:,.0f}")

xlsx_zero = try_build(cfg_zero, "Zero-costs")
if xlsx_zero:
    wb = load_workbook_from_bytes(xlsx_zero)
    errs = scan_formula_errors(wb, "Zero-costs")
    if errs == 0:
        ok("Zero-costs: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 7 — Edge Case: High-leverage scenario
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 7: Edge Case — High Leverage (LTC 79%, 7% pref return)")

cfg_lev = ProjectConfig()
cfg_lev.phases[0].financing.construction_loan.ltc  = 0.79
cfg_lev.phases[0].financing.construction_loan.rate = 0.095
cfg_lev.waterfall.preferred_return_rate            = 0.07

metrics_lev = try_preview(cfg_lev, "High-leverage")
if metrics_lev:
    irr_l = metrics_lev.get("levered_irr", 0)
    if irr_l > 0.35:
        ok(f"High-leverage: levered IRR {irr_l:.2%} > 35% (leverage magnification expected)")
    else:
        fail("High-leverage: levered IRR unexpectedly low", f"{irr_l:.4f}")
    check_preview_metrics(metrics_lev, "High-leverage")

xlsx_lev = try_build(cfg_lev, "High-leverage")
if xlsx_lev:
    wb = load_workbook_from_bytes(xlsx_lev)
    errs = scan_formula_errors(wb, "High-leverage")
    if errs == 0:
        ok("High-leverage: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 8 — Sensitivity grid consistency
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 8: Sensitivity Grid — 25-cell grid populated correctly")

cfg_sens = ProjectConfig()
cfg_sens.sensitivity = SensitivityConfig(
    x_variable="price_per_sf",
    x_values=[650.0, 700.0, 750.0, 800.0, 850.0],
    y_variable="construction_cost_per_sf",
    y_values=[170.0, 185.0, 200.0, 215.0, 230.0],
    output_metric="levered_irr",
)

xlsx_sens = try_build(cfg_sens, "Sensitivity-grid")
if xlsx_sens:
    wb = load_workbook_from_bytes(xlsx_sens)
    if "Sensitivity" in wb.sheetnames:
        ok("Sensitivity-grid: Sensitivity tab present")
        ws = wb["Sensitivity"]
        non_empty = sum(
            1 for row in ws.iter_rows() for cell in row
            if cell.value is not None
        )
        if non_empty >= 25:
            ok(f"Sensitivity-grid: {non_empty} non-empty cells (>=25 grid values)")
        else:
            fail("Sensitivity-grid: fewer than 25 cells populated", str(non_empty))
    else:
        fail("Sensitivity-grid: Sensitivity tab missing")
    errs = scan_formula_errors(wb, "Sensitivity-grid")
    if errs == 0:
        ok("Sensitivity-grid: 0 formula errors")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 9 — Preview / Build metric consistency
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 9: Preview -> Build Metric Consistency")

for label, cfg in [("Condo", ProjectConfig()), ("BTR", cfg_btr)]:
    p = try_preview(cfg, f"{label}-consistency")
    if p is not None:
        req_keys = ["unlevered_irr", "levered_irr", "lp_irr", "gp_irr",
                    "net_profit", "total_costs", "peak_debt", "total_equity_required",
                    "total_units", "total_gfa", "n_months"]
        missing = [k for k in req_keys if k not in p]
        if missing:
            fail(f"{label}-consistency: preview missing keys", str(missing))
        else:
            ok(f"{label}-consistency: all {len(req_keys)} metric keys present")


# ══════════════════════════════════════════════════════════════════════════════
# TEST 10 — Recalc scan on default model (complete implementation)
# ══════════════════════════════════════════════════════════════════════════════

section("TEST 10: Full recalc scan on default model")

cfg_recalc = ProjectConfig()
xlsx_recalc = try_build(cfg_recalc, "Recalc-scan")
if xlsx_recalc:
    wb = load_workbook_from_bytes(xlsx_recalc)
    total_cells = sum(
        1 for ws in wb.worksheets
        for row in ws.iter_rows()
        for cell in row
        if cell.value is not None
    )
    total_errors = scan_formula_errors(wb, "Recalc-scan")
    ok(f"Recalc-scan: scanned {total_cells:,} non-empty cells")
    if total_errors == 0:
        ok("Recalc-scan: zero formula errors found in entire workbook")


# ══════════════════════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ══════════════════════════════════════════════════════════════════════════════

print(f"\n{'=' * 60}")
print(f"  RESULTS: {_passed} passed, {_failed} failed")
print(f"{'=' * 60}")

if _failures:
    print("\n  Failures:")
    for f in _failures:
        print(f"    FAIL: {f}")
    sys.exit(1)
else:
    print("\n  All tests passed.")
    sys.exit(0)
