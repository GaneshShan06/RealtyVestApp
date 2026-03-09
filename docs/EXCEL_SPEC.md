# EXCEL_SPEC.md — Excel Output Specification

---

## Global Formatting Standards

### Fonts
- Body: Calibri 10pt
- Section headers: Calibri 12pt Bold
- Tab title (row 1): Calibri 14pt Bold
- Numbers: Calibri 10pt

### Color Coding (Mandatory)
- **Blue text (RGB 0,0,255)**: Hardcoded user inputs — cells the user may change
- **Black text (RGB 0,0,0)**: All formulas — never hardcode a calculated value
- **Green text (RGB 0,128,0)**: Cross-sheet links (=Config!C5)
- **Red bold text (RGB 255,0,0)**: Warnings, errors, cells requiring attention
- **Yellow background (RGB 255,255,0)**: Key assumption cells requiring user review

### Number Formats
| Type | Format String | Example |
|------|--------------|---------|
| Currency ($000s) | `$#,##0;($#,##0);"-"` | $1,234 |
| Currency ($MM) | `$#,##0.0;($#,##0.0);"-"` | $1.2 |
| Percentage | `0.0%;(0.0%);"-"` | 8.5% |
| IRR / Rate | `0.00%;(0.00%);"-"` | 15.25% |
| Multiple | `0.00"x";(0.00"x");"-"` | 2.15x |
| Integer count | `#,##0;(#,##0);"-"` | 736 |
| SF | `#,##0" SF";(#,##0" SF");"-"` | 12,500 SF |
| Date | `MM/DD/YYYY` | 03/15/2025 |
| Year | Text, not number | 2025 |
| Zero | Always display as `-` (built into format string above) |

### Negative Numbers
Always use parentheses `(1,234)` — never a minus sign `-1,234`.

### Column Widths
- Label columns (A–B): 30–40 characters wide
- Unit/format column: 12 wide
- Monthly data columns: 10 wide
- Summary value columns: 16 wide

### Row Heights
- Section header rows: 20pt
- Data rows: 15pt
- Spacer rows: 6pt

### Borders
- Thick border above totals rows
- Thin border below section headers
- No internal grid lines on data tables (use alternating row shading instead)

### Alternating Row Shading
- Odd data rows: white (RGB 255,255,255)
- Even data rows: light grey (RGB 242,242,242)
- Section header rows: dark navy (RGB 31,73,125) with white bold text

---

## Tab Specifications

---

### Tab: Cover

**Purpose**: Title page and project identification.

**Layout**:
- Row 1: Project name (large, 20pt bold, merged A1:H1)
- Row 2: Project address
- Row 3: Asset type | Number of phases | State
- Row 4: blank
- Row 5: Developer / Sponsor name
- Row 6: Report type (varies by role — see USER_ROLES.md)
- Row 7: Model version date
- Row 8: blank
- Row 9: "CONFIDENTIAL — FOR DISCUSSION PURPOSES ONLY"
- Row 10+: Color coding legend

**Styling**: Dark navy background (RGB 31,73,125), white text. Professional letterhead feel.

---

### Tab: Dashboard

**Purpose**: Executive summary. One-page overview of the entire deal.

**Sections**:
1. **KEY RETURNS** (row 3): Unlevered IRR | Levered IRR (Project) | LP IRR | Net Profit
2. **RETURNS BY PHASE** (row 8): Phase I / Phase II / Consolidated — Unlevered IRR, Levered IRR, Cash-on-Cash, Net Profit
3. **PROJECT SUMMARY** (row 15): Region, Active Phases, Total Units, Total GFA, Total GSA, Avg Price/Unit, Total Cost, Max Debt
4. **SOURCES & USES SUMMARY** (row 25): Construction Financing | Land Loan | Deposits | LP Equity | GP Equity vs. Land | Construction Costs | Commissions | Fees
5. **KEY DATES** (row 33): Per phase — Land Purchase, Sales Start, Construction Start, Construction End, Final Closing

**All values pull from Consolidated and Config via green cross-sheet links.**

---

### Tab: Config

**Purpose**: All user assumptions in one place. The only tab where blue input cells exist (other than per-phase assumption tabs).

**Sections**:
1. GENERAL PROJECT INFO: name, address, developer, LP investor, model date
2. REGION & TAX SETTINGS: state, sales tax %, transfer tax %, builder warranty $/unit, impact fees $/unit
3. PHASE CONFIGURATION: number of phases, active toggles
4. CURRENCY & DISPLAY: $000s vs $MM
5. CELL COLOR LEGEND

---

### Tab: Phase [N] (repeated per active phase)

**Purpose**: Full monthly cash flow model for one phase.

**Column structure**:
- Column A: Section label (frozen)
- Column B: Row label (frozen)
- Column C: Units/format indicator
- Column D: Check/totals column
- Columns E+: One column per month (model start → model end)

**Row sections (in order)**:

```
1.  TIMELINE FLAGS
    - Sales Period flag [0/1]
    - Construction Period flag [0/1]
    - Final Closing flag [0/1]
    - Rental Period flag [0/1] (BTR only)

2.  AREA METRICS
    - Total GFA (SF)
    - Total Residential GSA (SF)
    - Total Commercial GSA (SF)

3.  SALES SCHEDULE — RESIDENTIAL
    - Monthly Units Sold (by unit type)
    - Cumulative Units Sold
    - % of Total Sold
    - Pre-sale trigger flag (≥70% sold)
    - Price per Unit (by type, inflation-adjusted)
    - Deposit 1 receipts ($)
    - Deposit 2 receipts ($)
    - Deposit 3 receipts ($)
    - Total Deposits Received
    - Final Closing Proceeds
    - Gross Revenue (total)

4.  SALES SCHEDULE — COMMERCIAL (mixed-use)
    - NNN Rent income
    - Disposition proceeds

5.  REVENUE SUMMARY
    - Total Gross Revenue
    - Sales Commissions
    - Closing Costs
    - Transfer Tax
    - Net Revenue

6.  COST SCHEDULE
    - Land Cost
    - Hard Costs (draw curve × total)
    - Contingency
    - Soft Costs
    - Developer Fee
    - Marketing
    - Builder Warranty
    - Impact Fees
    - Property Tax
    - Insurance
    - Total Costs

7.  UNLEVERED CASH FLOW
    - Net Revenue
    - (Total Costs)
    - Unlevered Free Cash Flow

8.  FINANCING — LAND LOAN
    - Loan Proceeds
    - Interest Expense
    - Principal Repayment
    - Ending Balance

9.  FINANCING — CONSTRUCTION LOAN
    - Draw (from hard cost schedule)
    - Interest Accrued / Capitalized
    - Principal Repayment
    - Ending Balance
    - LTC % (running)

10. FINANCING — MEZZANINE (if enabled)
    - Draw
    - Interest (cash pay)
    - PIK Accrual
    - Repayment
    - Ending Balance

11. LEVERED CASH FLOW TO EQUITY
    - Net Revenue
    - (Total Costs)
    - + Debt Proceeds
    - (Debt Repayment)
    - (Interest Paid)
    - = Levered Free Cash Flow
```

---

### Tab: Consolidated

**Purpose**: All phases combined into a single monthly timeline.

**Structure**: Same row layout as Phase tab, but values are `=SUM(PhaseI!colX + PhaseII!colX + ...)` for each active phase.

**Additional section** at bottom:
- Consolidated Unlevered IRR
- Consolidated Levered IRR
- Equity Multiple

---

### Tab: Waterfall

**Purpose**: LP/GP distribution calculation.

**Sections**:
1. CAPITAL STRUCTURE: LP equity, GP equity, total equity, LP%, GP%
2. TOTAL PROFIT AVAILABLE FOR DISTRIBUTION
3. STEP 1 — Return of Capital: LP ROC, GP ROC
4. STEP 2 — Preferred Return: rate, hold period, LP pref, GP pref
5. STEP 3 — GP Catch-up (if enabled)
6. STEP 4 — Tier 1 Split: hurdle, band, LP share, GP share
7. STEP 5 — Tier 2 Split (if enabled)
8. STEP 6 — Tier 3 Split (if enabled)
9. TOTAL DISTRIBUTIONS: LP total, GP total
10. RETURNS SUMMARY: LP IRR, LP EM, GP IRR, GP EM, Project IRR, Project EM

---

### Tab: Sensitivity

**Purpose**: 2D sensitivity table showing how a selected output metric varies across two user-selected variables.

**Layout**:
- Top-left cell: output metric label (e.g., "LP IRR")
- Row headers: Y-variable values (5 rows)
- Column headers: X-variable values (5 columns)
- Interior 5×5 grid: calculated output values
- Color gradient: green (best) → yellow → red (worst) via conditional formatting

**Label rows** above the table:
- X-axis variable: [user selection]
- Y-axis variable: [user selection]
- Base case values highlighted with bold border

---

### Tab: Stress Test

**Purpose**: Shows key metrics under predefined stress scenarios.

**Scenarios** (columns):
- Base Case
- Absorption Delay +3 months
- Absorption Delay +6 months
- Cost Overrun +10%
- Cost Overrun +15%
- Combined: Delay +6 months + Cost +10%

**Metrics** (rows):
- Unlevered IRR
- LP IRR
- Net Profit ($)
- Total Cost ($)
- Max Loan Balance ($)
- LTC %
- Repayment Date
- Interest Reserve Adequacy

---

### Tab: Checks

**Purpose**: Formula integrity and model balance checks.

**Checks included**:
- Sources = Uses (balance check, should be $0)
- Total units sold = total units available
- Sum of draw curve percentages = 100%
- Loan repayment ≤ loan drawn
- IRR calculation convergence (non-null)
- No #REF!, #DIV/0!, #VALUE!, #N/A errors (auto-checked)

**Display**: Each check shows PASS (green) or FAIL (red bold).

---

## Excel Engine Implementation Notes

1. **Never hardcode calculated values** — every number that is derived must be an Excel formula
2. **Cross-sheet references** use the format `=SheetName!CellRef` and are colored green
3. **Named ranges** are used for key assumption cells (e.g., `inflation_rate`, `construction_loan_rate`)
4. **Freeze panes** on all cash flow tabs: freeze columns A–D and rows 1–7
5. **Print setup**: All tabs set to landscape, fit to 1 page wide, repeat rows 1–7 as header
6. **Tab colors**: 
   - Config/Cover: dark navy
   - Phase tabs: blue
   - Consolidated: dark green
   - Waterfall: purple
   - Outputs/Dashboard: dark grey
   - Sensitivity/Stress: orange
   - Checks: red
