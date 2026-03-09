# USER_ROLES.md — User Role Profiles & View Logic

---

## Core Principle

One financial model engine produces all outputs. The user's **role** controls:
1. Which **Excel tabs** appear in the downloaded file
2. Which **summary panels** appear in the web UI preview
3. The **tone and labeling** of the Cover tab

The underlying calculations never change by role — only the presentation layer changes.

---

## Role Definitions & Excel Tab Sets

### Role 1: Developer / Sponsor

**Who they are**: The project developer or their in-house financial analyst. Needs maximum detail to run the project, report to partners, and stress-test assumptions.

**What they care about**:
- Total project profit and developer fee
- GP promote / developer's share of the waterfall
- Construction cost control and contingency
- Phase-by-phase performance
- Sensitivity to pricing and construction cost

**Excel tabs included** (all tabs):
- Cover
- Dashboard
- Config (all assumptions)
- Outputs (full returns summary — all 5 layers)
- Consolidated (monthly cash flow, all phases combined)
- Phase I (monthly cash flow detail)
- Phase II (if active)
- Phase III (if active)
- Phase IV (if active)
- Waterfall (LP/GP distribution schedule)
- Sensitivity (2D table, user-configured axes)
- Checks (formula integrity checks)

**Web UI preview panels**:
- Key Returns: Unlevered IRR, Levered IRR (GP), Levered IRR (LP), Equity Multiple, Net Profit
- Project Summary: Total units, Total GFA, Total cost, Max debt, Developer fee
- Sources & Uses summary
- Phase timeline bar chart
- Top 3 sensitivity outputs

---

### Role 2: Construction Lender / Banker

**Who they are**: A construction lender, bank credit officer, or their analyst underwriting a construction loan.

**What they care about**:
- Loan sizing vs. LTC and LTV
- Monthly draw schedule and peak loan balance
- Interest reserve adequacy
- Repayment timing (closings)
- Stress scenarios: cost overrun, absorption delay
- Completion guarantee and recourse exposure

**Excel tabs included**:
- Cover
- Project Summary (single-tab summary of project, costs, revenue, key dates)
- Construction Loan (draw schedule, interest accrual, repayment, coverage ratios)
- Debt Service (monthly loan balance, interest, repayment waterfall)
- Stress Test (absorption delay +3/6/12 months, cost overrun +5/10/15%)
- Capital Stack (sources & uses, LTC, LTV at various stages)

**Web UI preview panels**:
- Loan metrics: Max loan balance, LTC %, Peak interest reserve, Repayment date
- Coverage: Interest coverage at stabilization
- Stress: IRR and repayment date under 3 stress scenarios

**Simplified/hidden**:
- No LP/GP waterfall detail
- No developer fee breakdown
- No phase-level granularity (consolidated only)

---

### Role 3: Mezzanine Lender / Debt Fund

**Who they are**: A debt fund, bridge lender, or family office providing mezzanine capital behind the senior construction loan.

**What they care about**:
- Their position in the capital stack
- Coverage ratios (how much project value covers their position)
- IRR to their tranche under base and stress scenarios
- Repayment timing and exit options (sale, refinance, payoff)
- PIK accrual schedule if applicable

**Excel tabs included**:
- Cover
- Project Summary
- Capital Stack (full stack: land loan, construction loan, mezz, equity)
- Mezz Detail (balance, accrual, repayment schedule)
- Coverage Analysis (LTV at various stages, stress on value)
- Stress Test (same as lender tab but showing mezz coverage specifically)
- Sensitivity (exit cap rate vs. construction cost — showing mezz coverage ratio)

**Web UI preview panels**:
- Mezz metrics: Amount, rate, current/accrued, repayment date
- Coverage: Senior coverage, Total debt coverage, Mezz coverage
- IRR to mezz tranche under base / stress

---

### Role 4: LP Investor (Private Equity / Family Office)

**Who they are**: A limited partner writing an equity check. May be a PE fund, family office, HNWI, or institutional investor.

**What they care about**:
- LP IRR and equity multiple
- J-curve: when do they get capital back?
- Waterfall mechanics: exactly how is profit split?
- Sensitivity of their returns to project performance
- Comparison vs. their fund hurdle

**Excel tabs included**:
- Cover
- LP Summary (one-page: equity invested, distributions, IRR, EM, return of capital date)
- LP Cash Flows (monthly: equity calls, distributions, running balance)
- Waterfall (step-by-step distribution calculation)
- IRR Bridge (visual table showing what drives LP IRR — price/cost/timing)
- Sensitivity (output: LP IRR — axes: price/SF vs construction cost/SF)

**Web UI preview panels**:
- LP Returns: LP IRR, Equity Multiple, Total distributions, Net profit to LP
- J-curve chart (cumulative LP cash position over time)
- Waterfall summary: pref return amount, GP promote, LP take

**Simplified/hidden**:
- No construction draw detail
- No individual cost line items
- No phase-level breakdown (consolidated only)

---

### Role 5: Insurance Underwriter

**Who they are**: A title insurance, builder's risk, or completion guarantee underwriter assessing the project for coverage.

**What they care about**:
- Total insurable value (replacement cost)
- Construction cost breakdown and timeline
- Peak debt exposure
- Completion risk (who guarantees it? what's the backstop?)
- Project company solvency (can the sponsor cover a shortfall?)

**Excel tabs included**:
- Cover (includes developer/sponsor entity info)
- Project Summary (high-level: location, asset type, units, SF, cost, timeline)
- Capital Stack (total sources, peak debt, equity cushion)
- Construction Summary (GFA, hard cost breakdown, contingency, timeline)
- Insurable Values (land, hard costs, soft costs, total replacement cost)
- (No waterfall, no IRR, no sensitivity)

**Web UI preview panels**:
- Insurable value summary
- Construction timeline
- Peak debt exposure
- Equity cushion ($)

---

## Tab Visibility Matrix

| Tab | Developer | Lender | Mezz | LP Investor | Underwriter |
|-----|-----------|--------|------|-------------|-------------|
| Cover | ✓ | ✓ | ✓ | ✓ | ✓ |
| Dashboard | ✓ | — | — | — | — |
| Config | ✓ | — | — | — | — |
| Project Summary | ✓ | ✓ | ✓ | — | ✓ |
| Outputs (full) | ✓ | — | — | — | — |
| LP Summary | — | — | — | ✓ | — |
| LP Cash Flows | — | — | — | ✓ | — |
| Consolidated CF | ✓ | — | — | — | — |
| Phase I–IV | ✓ | — | — | — | — |
| Capital Stack | ✓ | ✓ | ✓ | — | ✓ |
| Construction Loan | ✓ | ✓ | — | — | — |
| Debt Service | ✓ | ✓ | — | — | — |
| Mezz Detail | ✓ | — | ✓ | — | — |
| Coverage Analysis | — | ✓ | ✓ | — | — |
| Waterfall | ✓ | — | — | ✓ | — |
| IRR Bridge | ✓ | — | — | ✓ | — |
| Sensitivity | ✓ | ✓ | ✓ | ✓ | — |
| Construction Summary | ✓ | — | — | — | ✓ |
| Insurable Values | — | — | — | — | ✓ |
| Stress Test | ✓ | ✓ | ✓ | — | — |
| Checks | ✓ | — | — | — | — |

---

## Implementation Notes

### In the Excel Engine
```python
def get_tabs_for_role(role: str, num_phases: int, config: dict) -> list[str]:
    base_tabs = TAB_VISIBILITY_MATRIX[role]
    phase_tabs = [f"Phase {i}" for i in range(1, num_phases + 1)] if role == "developer" else []
    return base_tabs + phase_tabs

def build_workbook(project_config, role):
    tabs = get_tabs_for_role(role, project_config.num_phases, project_config)
    wb = Workbook()
    for tab_name in tabs:
        build_tab(wb, tab_name, project_config)
    return wb
```

### Cover Tab Customization by Role
- **Developer**: "Development Financial Analysis — Confidential"
- **Lender**: "Construction Loan Underwriting Package"
- **Mezz**: "Mezzanine Investment Analysis"
- **LP**: "Investment Summary — LP Returns"
- **Underwriter**: "Project Underwriting — Insurance Assessment"

### Future: Role Stacking (V2)
Allow a user to generate a single workbook with tabs for multiple roles — e.g., a developer preparing a full financing package that includes both the lender tabs and the LP tabs in one file.
