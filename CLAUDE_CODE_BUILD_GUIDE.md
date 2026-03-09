# CLAUDE_CODE_BUILD_GUIDE.md — Step-by-Step Instructions for Building DevModel Pro with Claude Code

---

## How to Use This Guide

This document contains the exact prompts to feed into Claude Code, in order, to build the entire application. Each session is a self-contained unit of work. Copy-paste the prompts in sequence. Wait for Claude Code to finish each step before moving to the next.

**Rules:**
- Start every session with the "Session Start" prompt
- Never skip ahead — the build order is deliberate
- After each step, verify the output before proceeding
- If something breaks, use the "Debug" prompt template at the bottom

---

## Pre-Setup: File Structure

Before starting, ensure these files are in your project root:
```
/project-root/
├── CLAUDE.md
├── MARKETING_ROLLOUT.md
├── UI_DEFAULTS_VALIDATION.md
├── CLAUDE_CODE_BUILD_GUIDE.md   (this file)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATA_MODEL.md
│   ├── EXCEL_SPEC.md
│   ├── PRD.md
│   └── USER_ROLES.md
└── tasks/
    ├── 01_excel_engine.md
    ├── 02_web_ui.md
    └── 03_auth_payments.md
```

---

# SESSION 1: Project Scaffold & Data Schemas

## Session Start Prompt
```
Read CLAUDE.md completely. Then read docs/ARCHITECTURE.md and tasks/01_excel_engine.md.
Tell me what we're building, what the layer model is, and confirm the build order
before writing any code.
```

## Step 1.1: Create Directory Structure
```
Create the full backend directory structure from docs/ARCHITECTURE.md.
Include all __init__.py files. Do not write any logic yet — just the empty files
with docstrings explaining what each module will contain.

Directory structure:
backend/
├── excel_engine/
│   ├── __init__.py
│   ├── builder.py
│   ├── layers/
│   │   ├── __init__.py
│   │   ├── layer0_project.py
│   │   ├── layer1_unlevered.py
│   │   ├── layer2_senior_debt.py
│   │   ├── layer3_mezz.py
│   │   ├── layer4_waterfall.py
│   │   └── layer5_investors.py
│   ├── tabs/
│   │   ├── __init__.py
│   │   ├── tab_cover.py
│   │   ├── tab_dashboard.py
│   │   ├── tab_config.py
│   │   ├── tab_phase.py
│   │   ├── tab_consolidated.py
│   │   ├── tab_waterfall.py
│   │   ├── tab_sensitivity.py
│   │   └── tab_outputs.py
│   ├── formatting/
│   │   ├── __init__.py
│   │   ├── styles.py
│   │   └── templates.py
│   └── utils/
│       ├── __init__.py
│       ├── irr.py
│       ├── draw_curves.py
│       └── date_utils.py
├── api/
│   ├── __init__.py
│   ├── main.py
│   ├── routes/
│   │   └── __init__.py
│   └── schemas/
│       ├── __init__.py
│       └── project.py
└── scripts/
    └── recalc.py

Also install dependencies: pip install openpyxl numpy-financial scipy fastapi uvicorn pydantic
```

## Step 1.2: Build Pydantic Schemas
```
Read docs/DATA_MODEL.md completely — every field, every type, every constraint.

Now build api/schemas/project.py with complete Pydantic v2 models.
Every field must have:
- Correct Python type
- A sensible default value (use the defaults from UI_DEFAULTS_VALIDATION.md)
- Field descriptions
- Validators where needed (e.g., LP% + GP% must equal 1.0)

Models needed:
- UnitMix
- DepositStructure
- PhaseTiming
- PhaseCosts
- LandLoan, ConstructionLoan, MezzFinancing, PermanentLoan
- PhaseFinancing (contains all 4 loan types)
- Phase (contains unit_mix, timing, costs, financing)
- WaterfallTier
- WaterfallConfig
- SensitivityConfig
- ProjectConfig (top-level, contains everything)

CRITICAL: Every field must have a default value so that ProjectConfig() with no 
arguments produces a valid, complete configuration matching the Austin Condo Template
in UI_DEFAULTS_VALIDATION.md.

After building the schemas, write a test at the bottom of the file:
if __name__ == "__main__":
    config = ProjectConfig()  # should work with zero arguments
    print(config.model_dump_json(indent=2))
    
Run the test and show me the output.
```

## Step 1.3: Verify Schemas
```
Run: python api/schemas/project.py

Verify:
1. It produces valid JSON with no errors
2. All default values match the Austin Condo Template
3. The JSON round-trips: ProjectConfig(**json.loads(config.model_dump_json())) works

Fix any issues before proceeding.
```

---

# SESSION 2: Utility Functions & Layer 0

## Session Start Prompt
```
Read CLAUDE.md. Then read docs/ARCHITECTURE.md (Layer 0 section) and 
docs/DATA_MODEL.md (calculation formulas). We're building the core calculation 
utilities and Layer 0 (unlevered cash flows).
```

## Step 2.1: IRR Utility
```
Build utils/irr.py with these functions:

1. calculate_irr(cash_flows: list[float]) -> float | None
   - Takes monthly cash flows
   - Returns ANNUAL IRR (convert from monthly)
   - Handle edge cases: all zeros, no sign change, non-convergence
   
2. equity_multiple(cash_flows: list[float]) -> float
   - Returns sum(positives) / abs(sum(negatives))
   - Handle division by zero

3. profit_margin(net_profit: float, gross_revenue: float) -> float

Test with the known case from tasks/01_excel_engine.md:
cash_flows = [-1000000] + [0]*23 + [1500000]
Expected annual IRR: ~22.5%

Run the test and show the result.
```

## Step 2.2: Draw Curves
```
Build utils/draw_curves.py with:

1. s_curve_draws(total_cost: float, duration_months: int, alpha=2.5, beta=2.5) -> list[float]
   - Uses scipy.stats.beta CDF
   - Returns monthly draw amounts that sum exactly to total_cost
   
2. linear_draws(total_cost: float, duration_months: int) -> list[float]
   - Equal monthly draws
   
3. front_loaded_draws(total_cost: float, duration_months: int) -> list[float]
   - Alpha=2.0, beta=4.0 (heavier early)
   
4. back_loaded_draws(total_cost: float, duration_months: int) -> list[float]
   - Alpha=4.0, beta=2.0 (heavier late)
   
5. get_draw_curve(curve_type: str, total_cost: float, duration: int, manual: list | None) -> list[float]
   - Dispatcher function

Test the S-curve:
draws = s_curve_draws(10_000_000, 24)
- Must sum to exactly $10,000,000 (within $1 tolerance)
- draws[0] < draws[12] (slow start)
- draws[12] > draws[23] (slow finish)
- Print the monthly draws so I can verify the shape

Run tests and show output.
```

## Step 2.3: Date Utilities
```
Build utils/date_utils.py with:

1. months_between(date1, date2) -> int
2. add_months(date, months: int) -> date
3. month_index(date, model_start_date) -> int
   - Returns the 0-based month index for a date relative to model start
4. generate_month_labels(start_date, num_months) -> list[str]
   - Returns ["Jan-25", "Feb-25", ...] for Excel column headers
5. total_model_months(config) -> int
   - Calculates total months needed based on all phase timelines

Test with model_start_date = 2025-01-01:
- month_index(2025-03-01, 2025-01-01) should return 2
- add_months(2025-01-01, 24) should return 2027-01-01
- generate_month_labels(2025-01-01, 3) should return ["Jan-25", "Feb-25", "Mar-25"]

Run tests and show output.
```

## Step 2.4: Layer 0 — Unlevered Cash Flows
```
Read docs/ARCHITECTURE.md Layer 0 section and docs/DATA_MODEL.md calculation formulas.

Build layers/layer0_project.py with a function:

def calculate_layer0(phase_config, model_start_date, total_months) -> dict:
    """
    Returns a dictionary of monthly arrays (each is a list of floats, length = total_months):
    - revenue_gross: monthly gross revenue from unit sales/closings
    - revenue_deposits: monthly deposit receipts
    - revenue_final_closing: monthly final closing proceeds
    - cost_land: land cost (single month)
    - cost_hard: hard construction costs (draw curve)
    - cost_contingency: contingency on hard costs
    - cost_soft: soft costs (60% pre-construction, 40% during)
    - cost_dev_fee: developer fee (pro-rata over construction)
    - cost_commissions: sales commissions (at closing)
    - cost_marketing: marketing (spread over sales period)
    - cost_warranty: builder warranty (at closing)
    - cost_impact_fees: impact fees (at closing)
    - cost_transfer_tax: transfer tax (at closing)
    - cost_property_tax: property tax (monthly during construction)
    - cost_insurance: insurance (monthly during construction)
    - ufcf: unlevered free cash flow (revenue - all costs)
    """

Key logic:
- Sales schedule: assume linear absorption from sales_start until pre-sale trigger, 
  then remaining units sold over construction period
- Deposits collected per the deposit structure timing
- Final closing proceeds = unit price - deposits already collected, 
  paid at final_closing_date
- Hard costs follow the draw curve over construction period
- Apply inflation to hard costs: inflate by (inflation_rate)^(months/12)

Use the default ProjectConfig() to test. Print:
- Total gross revenue
- Total costs
- Net profit
- Monthly UFCF array (just first and last 5 months)
- Unlevered IRR (using utils/irr.py)

Run and show output.
```

---

# SESSION 3: Layers 1–4 (Financing & Waterfall)

## Session Start Prompt
```
Read CLAUDE.md. Read docs/ARCHITECTURE.md (Layers 1–4) and docs/DATA_MODEL.md 
(financing and waterfall sections). We're building the financing layers and waterfall.
```

## Step 3.1: Layer 1 — Unlevered Returns
```
Build layers/layer1_unlevered.py:

def calculate_layer1(ufcf: list[float], total_revenue: float, total_cost: float) -> dict:
    """
    Takes the UFCF array from Layer 0 and calculates:
    - unlevered_irr: annual IRR of the UFCF array
    - equity_multiple: sum(positive UFCF) / abs(sum(negative UFCF))
    - net_profit: sum of all UFCF
    - profit_margin: net_profit / total_revenue
    """

Test with Layer 0 output from default config. Show results.
```

## Step 3.2: Layer 2 — Senior Debt
```
Build layers/layer2_senior_debt.py:

def calculate_layer2(layer0: dict, phase_config, model_start_date, total_months) -> dict:
    """
    Calculates land loan and construction loan cash flows.
    
    Returns monthly arrays:
    - land_loan_proceeds, land_loan_interest, land_loan_repayment, land_loan_balance
    - const_loan_draws, const_loan_interest, const_loan_repayment, const_loan_balance
    - total_debt_proceeds, total_debt_service
    - levered_free_cash_flow: UFCF + debt_proceeds - debt_service
    """

Land loan logic (from docs/ARCHITECTURE.md):
- Funded at land_close_date
- Interest accrues monthly: balance * rate / 12
- Repaid in full at first construction draw
- Origination fee paid at funding

Construction loan logic:
- Draws follow hard cost draw schedule (but capped at LTC × total_cost)
- Interest accrues monthly on drawn balance
- If capitalized: interest added to balance
- Repaid pro-rata from closing proceeds
- Origination fee paid at first draw

Test with default config. Print:
- Max land loan balance
- Max construction loan balance
- Total interest paid
- Levered IRR
- Show that LFCF = UFCF + debt proceeds - debt service for each month

Run and show output.
```

## Step 3.3: Layer 3 — Mezzanine
```
Build layers/layer3_mezz.py:

def calculate_layer3(layer2_lfcf: list[float], phase_config, model_start_date, total_months) -> dict:
    """
    If mezz is disabled, returns layer2 LFCF unchanged.
    If enabled, calculates mezz draws, interest, repayment.
    Returns the residual cash flow to common equity.
    """

For the default config, mezz is disabled. Test with mezz disabled (pass-through).
Then test with a modified config where mezz is enabled:
- mezz_amount = $3,000,000
- mezz_rate = 12%
- payment_type = "pik"

Show both results.
```

## Step 3.4: Layer 4 — Waterfall
```
Read docs/DATA_MODEL.md "Waterfall Distribution Logic" section very carefully.
Walk me through your understanding of the waterfall steps BEFORE writing any code.

Then build layers/layer4_waterfall.py:

def calculate_layer4(equity_cash_flows: list[float], waterfall_config, lp_pct, gp_pct) -> dict:
    """
    Distributes total project profit through the LP/GP waterfall.
    
    Returns:
    - lp_invested, gp_invested
    - lp_roc, gp_roc (return of capital)
    - lp_pref, gp_pref (preferred return)
    - gp_catchup (catch-up amount)
    - tier_distributions: list of {tier, lp_share, gp_share}
    - lp_total, gp_total
    - lp_irr, gp_irr, lp_em, gp_em
    - lp_cash_flows, gp_cash_flows (monthly arrays for IRR calc)
    """

CRITICAL: The waterfall is applied to AGGREGATE profit for condo/for-sale projects 
(not monthly). Build the LP and GP monthly cash flow arrays for IRR calculation:
- Equity invested months: LP gets lp_pct of negative LFCF, GP gets gp_pct
- Distribution month(s): allocated per waterfall logic

Test with default config. Show step-by-step waterfall output:
- Total profit available
- Each waterfall step amount
- LP total vs GP total
- LP IRR and EM
- GP IRR and EM
```

---

# SESSION 4: Excel Formatting & Cover/Config Tabs

## Session Start Prompt
```
Read CLAUDE.md. Read docs/EXCEL_SPEC.md completely — every formatting rule, every 
color code, every number format. We're building the Excel formatting module and the 
first two tabs.
```

## Step 4.1: Formatting Module
```
Build formatting/styles.py with all named styles from docs/EXCEL_SPEC.md:

Create openpyxl NamedStyle objects:
- input_cell: Calibri 10pt, blue text (0,0,255), no fill
- formula_cell: Calibri 10pt, black text (0,0,0), no fill
- link_cell: Calibri 10pt, green text (0,128,0), no fill
- header_cell: Calibri 12pt bold, dark navy bg (31,73,125), white text
- section_header: Calibri 12pt bold, dark navy bg, white text
- total_row: Calibri 10pt bold, black text, thick top border
- warning_cell: Calibri 10pt bold, red text (255,0,0)
- assumption_cell: Calibri 10pt, blue text, yellow background (255,255,0)

Number format strings (from EXCEL_SPEC.md):
- currency_thousands: '$#,##0;($#,##0);"-"'
- currency_millions: '$#,##0.0;($#,##0.0);"-"'
- percentage: '0.0%;(0.0%);"-"'
- irr_format: '0.00%;(0.00%);"-"'
- multiple_format: '0.00"x";(0.00"x");"-"'
- integer_format: '#,##0;(#,##0);"-"'
- sf_format: '#,##0" SF";(#,##0" SF");"-"'
- date_format: 'MM/DD/YYYY'

Also build formatting/templates.py with helper functions:
- apply_section_header(ws, row, text, col_span)
- apply_data_row(ws, row, label, values, style, number_format)
- apply_alternating_shading(ws, start_row, end_row, start_col, end_col)
- freeze_panes(ws, freeze_cell="E8")
- set_print_setup(ws)
- set_column_widths(ws, label_width=35, data_width=12)

Test by creating a dummy workbook with one sheet that demonstrates every style.
Save as test_formatting.xlsx. Open it and verify visually.
```

## Step 4.2: Cover Tab
```
Build tabs/tab_cover.py following docs/EXCEL_SPEC.md Cover tab spec exactly.

def build_cover_tab(wb, config):
    """Builds the Cover sheet with project identification and color legend."""

Layout per spec:
- Row 1: Project name (20pt bold, merged A1:H1)
- Row 2: Address
- Row 3: Asset type | Phases | State
- Row 5: Developer name (use project name for now)
- Row 6: Report type (varies by role — use the labels from USER_ROLES.md)
- Row 7: Model date
- Row 9: "CONFIDENTIAL — FOR DISCUSSION PURPOSES ONLY"
- Row 11+: Color coding legend

Dark navy background, white text. Tab color: dark navy.

Test: generate a workbook with just the Cover tab using default config.
Save and verify.
```

## Step 4.3: Config Tab
```
Build tabs/tab_config.py following docs/EXCEL_SPEC.md Config tab spec.

def build_config_tab(wb, config):
    """Builds the Config sheet with all user assumptions."""

Sections per spec:
1. GENERAL PROJECT INFO
2. REGION & TAX SETTINGS
3. PHASE CONFIGURATION
4. UNIT MIX (per phase)
5. TIMING
6. COSTS
7. FINANCING
8. WATERFALL
9. SENSITIVITY
10. COLOR LEGEND

CRITICAL: All user-input cells must use the input_cell style (blue text).
All labels are black. Use named ranges for key assumption cells.
Tab color: dark navy.

Test: generate with Cover + Config tabs. Verify all values from default config appear.
```

---

# SESSION 5: Phase Tab (The Big One)

## Session Start Prompt
```
Read CLAUDE.md. Read docs/EXCEL_SPEC.md "Tab: Phase [N]" section — every row section,
every column structure. Read docs/DATA_MODEL.md for all formulas. This is the most
complex tab. Take your time and plan carefully.
```

## Step 5.1: Plan the Phase Tab
```
Before writing ANY code, read docs/EXCEL_SPEC.md Phase tab specification completely.

List out:
1. Every row section (Timeline Flags, Area Metrics, Sales Schedule, etc.)
2. How many rows each section needs
3. Which cells are formulas vs. inputs vs. links
4. The column structure (A=section, B=label, C=units, D=totals, E+=monthly data)

Write this plan as comments at the top of tabs/tab_phase.py.
Show me the plan before coding.
```

## Step 5.2: Build the Phase Tab
```
Now implement tabs/tab_phase.py following your plan.

def build_phase_tab(wb, phase_config, layer0_data, layer2_data, layer3_data, 
                     model_start_date, total_months, phase_num):

CRITICAL RULES (from CLAUDE.md):
- EVERY calculated value must be an Excel formula, not a hardcoded number
- Use =SUM(), =IF(), cell references — never write a Python-calculated value
  into a formula cell
- Cross-sheet references to Config tab use green text
- Input cells use blue text
- Freeze panes at E8

For the monthly data columns:
- Write Excel formulas that reference the Config tab for assumptions
- Hard cost draws should reference the draw curve from Config
- Interest calculations should be cell formulas: =prior_balance * rate / 12
- Running balances should be formulas: =prior_month + draws - repayments

This is the hardest part of the build. Take it section by section.
After each section, tell me what you've built before moving to the next.

Test after completion: generate a workbook with Cover + Config + Phase I.
Run recalc if available, otherwise open in Excel and verify formulas work.
```

---

# SESSION 6: Remaining Tabs

## Session Start Prompt
```
Read CLAUDE.md. Read docs/EXCEL_SPEC.md for the remaining tab specs:
Consolidated, Waterfall, Sensitivity, Dashboard, Outputs, Checks.
```

## Step 6.1: Consolidated Tab
```
Build tabs/tab_consolidated.py:

def build_consolidated_tab(wb, config, all_phase_data, total_months):

Same row structure as Phase tab, but values are =SUM(PhaseI!cell + PhaseII!cell + ...).
Only sum active phases. All values must be Excel formulas (green cross-sheet links).
Add consolidated IRR, EM, and profit margin at the bottom.

Test with 1-phase default config (consolidated should equal Phase I).
```

## Step 6.2: Waterfall Tab
```
Build tabs/tab_waterfall.py:

def build_waterfall_tab(wb, config, waterfall_data):

Follow docs/EXCEL_SPEC.md Waterfall tab spec exactly:
1. Capital Structure section
2. Total Profit section
3. Steps 1-6 (ROC, Pref, Catch-up, Tiers 1-3)
4. Total Distributions
5. Returns Summary (LP IRR, LP EM, GP IRR, GP EM)

All values should be Excel formulas where possible. The waterfall steps
can use hardcoded values from the Python calculation since these are complex
iterative calculations that can't be expressed as simple Excel formulas.
But label them clearly.

Test: generate and verify waterfall math matches Layer 4 Python output.
```

## Step 6.3: Sensitivity Tab
```
Build tabs/tab_sensitivity.py:

def build_sensitivity_tab(wb, config, base_results):

Creates the 5x5 sensitivity grid. Each cell requires re-running the model
with modified inputs. In Excel, these will be hardcoded values (since Excel
can't run Python).

Layout per spec:
- Labels for X and Y variables
- 5x5 grid with conditional formatting (green-yellow-red gradient)
- Base case cell highlighted with bold border

Test: generate and verify the grid shows sensible variation around the base case.
```

## Step 6.4: Dashboard Tab
```
Build tabs/tab_dashboard.py:

def build_dashboard_tab(wb, config, results):

Follow docs/EXCEL_SPEC.md Dashboard spec. All values pull from other tabs
via green cross-sheet links where possible.

Sections: Key Returns, Returns by Phase, Project Summary, Sources & Uses, Key Dates.

Test: generate full workbook and verify Dashboard values match other tabs.
```

## Step 6.5: Checks Tab
```
Build tabs/tab_outputs.py and the Checks tab.

Checks tab verifies:
- Sources = Uses (should be $0 difference)
- Total units sold = total units available
- Draw curve sums to 100%
- Loan repayment ≤ loan drawn
- IRR convergence (non-null)
- No formula errors

Each check shows PASS (green) or FAIL (red bold).

Test: generate and verify all checks pass.
```

---

# SESSION 7: Builder & API

## Session Start Prompt
```
Read CLAUDE.md. Read docs/ARCHITECTURE.md API section and docs/USER_ROLES.md 
tab visibility matrix. We're assembling the builder and API.
```

## Step 7.1: Main Builder
```
Build builder.py:

def build_model(project_config: dict | ProjectConfig) -> BytesIO:
    """
    Main orchestrator. Takes a project config, builds the complete Excel workbook.
    Returns a BytesIO stream containing the .xlsx file.
    """

Steps:
1. Parse/validate config via Pydantic
2. Calculate all layers (0-4) for each phase
3. Determine tabs based on user role (use USER_ROLES.md matrix)
4. Build each tab in order
5. Apply global formatting
6. Return BytesIO

Also build:
def preview_model(project_config: dict | ProjectConfig) -> dict:
    """
    Fast path: calculates key metrics without building Excel.
    Returns dict with: unlevered_irr, levered_irr_lp, equity_multiple,
    total_cost, net_profit, profit_margin
    """

Test: 
result = build_model(ProjectConfig())
with open("test_output.xlsx", "wb") as f:
    f.write(result.getvalue())

Open the file and verify all tabs are present and working.
```

## Step 7.2: FastAPI Endpoints
```
Build api/main.py:

POST /api/generate
- Accepts: JSON body matching ProjectConfig schema
- Returns: .xlsx file as binary download
- Headers: Content-Disposition: attachment; filename="DevModel_{project_name}.xlsx"

POST /api/preview
- Accepts: JSON body matching ProjectConfig schema
- Returns: JSON with key metrics
- Must respond in < 2 seconds

GET /api/health
- Returns: {"status": "ok"}

Add CORS middleware for the React frontend (allow localhost:3000 and your production domain).

Test:
1. Start the server: uvicorn api.main:app --reload
2. POST to /api/preview with the default config JSON
3. POST to /api/generate and save the returned file
4. Verify both work correctly
```

## Step 7.3: Role-Based Tab Visibility
```
Read docs/USER_ROLES.md tab visibility matrix.

Implement get_tabs_for_role() in builder.py that returns the correct tab list
for each of the 5 roles.

Test: generate models for all 5 roles using the default config.
List the tabs in each output file and verify they match USER_ROLES.md exactly.

Show me the tab list for each role.
```

---

# SESSION 8: React Frontend — Scaffold & Types

## Session Start Prompt
```
Read CLAUDE.md and tasks/02_web_ui.md. Read UI_DEFAULTS_VALIDATION.md for all 
default values and helper text. We're building the React frontend.
```

## Step 8.1: Create React Project
```
Create the React project with TypeScript and Tailwind:

npx create-react-app frontend --template typescript
cd frontend
npm install tailwindcss @tailwindcss/forms
npm install react-hook-form zustand recharts axios
npm install react-router-dom @types/react-router-dom

Set up Tailwind config with the design palette from tasks/02_web_ui.md:
- Primary: dark navy (#1F4981)
- Secondary: white (#FFFFFF)
- Accent: gold (#C5A572)
- Background: #F8F9FA (light grey)
- Text: #1A1A2E (near-black)
- Error: #DC2626
- Warning: #F59E0B
- Success: #16A34A

Create the directory structure from tasks/02_web_ui.md.
```

## Step 8.2: TypeScript Types
```
Read docs/DATA_MODEL.md and api/schemas/project.py.

Create src/types/project.ts that mirrors the Pydantic schemas exactly.
Every interface must match the Python models field-for-field.

Also create src/types/defaults.ts that exports a DEFAULT_PROJECT_CONFIG object
with all the defaults from UI_DEFAULTS_VALIDATION.md. This object must be valid
against the TypeScript interfaces and must match the Python Pydantic defaults exactly.

This is the single source of truth for frontend defaults.
```

## Step 8.3: Zustand Store
```
Create src/store/projectStore.ts:

interface ProjectStore {
  config: ProjectConfig;              // current project config
  updateConfig: (path, value) => void; // deep update any field
  resetConfig: () => void;            // reset to defaults
  setConfig: (config) => void;        // set entire config (for load)
  isDirty: boolean;                   // unsaved changes flag
}

The updateConfig function must support deep path updates like:
updateConfig('phases.0.costs.hard_cost_per_sf', 220)

Create src/store/previewStore.ts:
- Holds the latest preview results
- Loading state
- Error state

Create src/store/authStore.ts:
- User object
- isAuthenticated
- subscription plan
```

---

# SESSION 9: React Frontend — Editor Form

## Session Start Prompt
```
Read CLAUDE.md, tasks/02_web_ui.md, and UI_DEFAULTS_VALIDATION.md.
We're building the multi-step editor form — the core of the frontend.
```

## Step 9.1: Editor Layout
```
Build src/pages/Editor.tsx:

Layout:
- Left sidebar: 8-step progress indicator (vertical)
- Center: current section form
- Right sidebar: live preview panel (fixed position)

Use React Router for section navigation: /editor/:projectId/section/:sectionNum

The progress indicator shows:
- Step name
- Green check if valid
- Yellow dot if partially filled
- Grey dot if not started
- Current step highlighted
```

## Step 9.2: Section 1 — Project Setup
```
Build src/components/editor/ProjectSetup.tsx

Read UI_DEFAULTS_VALIDATION.md Section 1 for all fields, defaults, and helper text.

Every field must have:
1. Label with red asterisk if required
2. Input pre-filled with the default value
3. Grey subtext below with helper text from UI_DEFAULTS_VALIDATION.md
4. (?) tooltip icon that shows expanded explanation
5. Inline validation on blur

For the State dropdown: when state changes, dispatch an action to update the 
transfer tax default in the costs section (per the state lookup table in 
UI_DEFAULTS_VALIDATION.md).

For Asset Type: when changed, show/hide the appropriate fields per the 
"Asset Type Switching Behavior" section of UI_DEFAULTS_VALIDATION.md.

Use react-hook-form for all form state. Register every field with validation rules.
```

## Step 9.3: Section 2 — Unit Mix & Revenue
```
Build src/components/editor/UnitMixRevenue.tsx

Read UI_DEFAULTS_VALIDATION.md Section 2.

Build a dynamic table where each row is a unit type.
Pre-fill with 3 rows (1BR, 2BR, 3BR) using the defaults.

Features:
- "Add Unit Type" button (max 6)
- "Remove" button on each row (min 1)
- Calculated fields shown in real-time:
  - Avg Price per Unit
  - Total Revenue (running total at top)
  - Total Units
  - Total GSA

For the Deposit Structure: show a sub-table below with 3 pre-filled deposits.
"Add Deposit" (max 5), "Remove Deposit" (min 1).
Show "Total deposit coverage: X% of purchase price" as calculated text.

If asset type is BTR, show rent fields instead of price fields 
(per Asset Type Switching Behavior).
```

## Step 9.4: Sections 3–7
```
Build the remaining editor sections one at a time.
For each section, follow UI_DEFAULTS_VALIDATION.md exactly for:
- Field list and order
- Default values
- Helper text
- Validation rules
- Calculated display fields
- Smart defaults that update based on other inputs

Sections:
3. src/components/editor/Timing.tsx
4. src/components/editor/Costs.tsx
5. src/components/editor/Financing.tsx (with collapsible cards for each loan type)
6. src/components/editor/WaterfallEquity.tsx
7. src/components/editor/SensitivitySettings.tsx

For Section 5 (Financing): each loan type is a collapsible card with an enable/disable
toggle. When disabled, the card is greyed out but fields are still visible with defaults
so users can see what they'd configure.

For Section 7 (Sensitivity): when user picks an X or Y variable, auto-populate the 
5 values as base_case × [0.85, 0.925, 1.0, 1.075, 1.15].

After building each section, verify it renders correctly and form state updates
in the Zustand store.
```

## Step 9.5: Section 8 — Review & Generate
```
Build src/components/editor/ReviewGenerate.tsx

Read UI_DEFAULTS_VALIDATION.md Section 8.

Layout:
- Read-only summary of ALL inputs, grouped by section
- Each section is collapsible with an "Edit" link back to that section
- Right sidebar: preview panel
- Pre-generate checklist (all must pass)
- Role selector (dropdown, defaults to current role)
- "Generate Model" button (large, prominent)

Generate flow:
1. User clicks "Generate Model"
2. Show loading overlay: spinner + "Building your model... (~10 seconds)"
3. POST to /api/generate with full config
4. On success: trigger file download, show success message
5. On error: show error details, suggest what to fix

Pre-generate checks (show green/red):
- All required fields filled
- Total units > 0
- Construction duration > 0
- Dates in valid order
- LP% + GP% = 100%
- Each waterfall tier LP + GP = 100%

If any check fails: show "Fix" link that navigates to the relevant section.
```

---

# SESSION 10: Preview Panel, Dashboard & Landing Page

## Session Start Prompt
```
Read CLAUDE.md and tasks/02_web_ui.md. We're building the live preview panel,
project dashboard, and landing page.
```

## Step 10.1: Live Preview Panel
```
Build src/components/editor/PreviewPanel.tsx

This is a fixed sidebar that calls POST /api/preview on every form change
(debounced 500ms via a useEffect hook).

Display:
- Unlevered IRR (formatted as 0.00%)
- LP IRR
- Equity Multiple (formatted as 0.00x)
- Total Project Cost (formatted as $#,###)
- Net Profit
- Profit Margin (formatted as 0.0%)
- Small J-curve sparkline (Recharts AreaChart, ~200px tall)
  - X-axis: months
  - Y-axis: cumulative cash position
  - Negative area: red
  - Positive area: green

Loading state: pulsing skeleton loaders for each metric.
Error state: show "—" with tooltip for failed calculations.
```

## Step 10.2: Dashboard
```
Build src/pages/Dashboard.tsx

Layout:
- Header: "Your Projects" + "New Project" button (gold accent)
- Grid of project cards (3 columns on desktop)
- Each card shows: project name, asset type badge, last modified, phase count, city/state
- Card actions: Open, Duplicate, Delete
- Empty state: illustration + "Create your first project" CTA

"New Project" flow:
1. Creates a new project with DEFAULT_PROJECT_CONFIG
2. Saves to Supabase (or local state for now)
3. Navigates to /editor/{projectId}/section/1

For now, use local state (array of projects in Zustand) — we'll wire Supabase in Session 12.
```

## Step 10.3: Landing Page
```
Build src/pages/Landing.tsx

Read MARKETING_ROLLOUT.md for positioning and messaging.
Read the design direction from tasks/02_web_ui.md.

Sections:
1. Hero: "Institutional-Quality Excel Models, Generated in 60 Seconds"
   - Subhead: value proposition
   - CTA: "Start for Free" → /signup
   - Secondary CTA: "See a Sample Model" → download sample xlsx
   
2. Feature Highlights (4 cards):
   - "Real Excel, Real Formulas" — transparent, auditable, no black boxes
   - "Role-Specific Views" — 5 stakeholder perspectives from one engine
   - "Live IRR Preview" — see returns update as you type
   - "Institutional Formatting" — color-coded, print-ready, presentation-quality

3. How It Works (3 steps):
   - Configure → Preview → Download
   
4. Role-Based Use Cases (5 roles, brief description)

5. Pricing Table:
   - Free: $0, 1 project, condo only, single phase
   - Pro: $29/mo, unlimited everything
   - Annual: $290/yr (save 17%)

6. Footer: links, copyright

Design: dark navy hero, white sections, gold accent on CTAs.
Dense but clean — target the Bloomberg Terminal aesthetic.
```

---

# SESSION 11: Polish & Error Handling

## Session Start Prompt
```
Read CLAUDE.md. We're doing a full review of the app for error handling,
edge cases, and UI polish.
```

## Step 11.1: Input Validation Sweep
```
Go through every form field in the editor and verify:

1. Every field has a pre-filled default value
2. Every field has helper subtext
3. Every field validates on blur with a specific error message
4. No field can be submitted as empty/null if it would break the engine
5. Calculated fields are read-only and update in real-time

Fix any missing validation. Pay special attention to:
- Negative numbers where only positive are valid
- Percentages entered as whole numbers (50 vs 0.50) — decide on one format and be consistent
- Date fields that must be in chronological order
- Array fields (unit mix, deposits, waterfall tiers) that need at least 1 entry
```

## Step 11.2: Error Boundary & API Error Handling
```
Add error handling throughout:

1. API calls: wrap in try/catch, show user-friendly error messages
2. Preview failures: show "—" for metrics, don't crash the UI
3. Generate failures: show error details in a modal with "Try Again" button
4. Network errors: show "Connection lost" toast with retry
5. Add a React error boundary at the app level

For the /api/generate endpoint: catch all exceptions and return a JSON error
response with a human-readable message, not a stack trace.
```

## Step 11.3: Financial Sanity Warnings
```
Implement the yellow warning system from UI_DEFAULTS_VALIDATION.md.

In the editor, show non-blocking yellow warning banners when:
- LTC > 80%
- Hard cost < $120/SF or > $500/SF
- IRR < 0%
- Developer fee > 6%
- Preferred return > 12%
- Land cost > 30% of total cost
- Any calculated field produces NaN or Infinity

Warnings should appear inline below the relevant field and also summarized
on the Review page.
```

---

# SESSION 12: Auth, Save/Load & Payments

## Session Start Prompt
```
Read CLAUDE.md and tasks/03_auth_payments.md. We're adding authentication,
project persistence, and Stripe payments.
```

## Step 12.1: Supabase Setup
```
Set up Supabase:

1. Create the projects table and subscriptions table 
   (SQL from tasks/03_auth_payments.md)
2. Enable Row Level Security
3. Set up Supabase Auth (email/password)
4. Install supabase-js in frontend: npm install @supabase/supabase-js
5. Install supabase-py in backend: pip install supabase

Create src/lib/supabase.ts with the Supabase client.
Create environment variables for SUPABASE_URL and SUPABASE_ANON_KEY.
```

## Step 12.2: Auth Flow
```
Build auth pages and flow:

1. src/pages/Auth.tsx — sign up / sign in toggle
2. Protected route wrapper: redirect to /login if not authenticated
3. Auth state in Zustand store
4. Auto-refresh session tokens

Test: sign up, sign in, sign out, sign back in.
Verify protected routes redirect correctly.
```

## Step 12.3: Project Save/Load
```
Wire up project persistence:

1. Save: POST project config to Supabase projects table
   - Auto-save every 30 seconds while editor is open
   - Manual save button in header
   - Show "Saved" / "Saving..." indicator
   
2. Load: fetch project config from Supabase, populate form
   - Dashboard fetches project list on mount
   - Click "Open" → load config into Zustand → navigate to editor
   
3. Duplicate: copy config JSON, save as new project with "(Copy)" suffix
4. Delete: confirm dialog, soft delete (set deleted_at timestamp)

Test the full cycle: create → edit → save → close → reopen → verify all values persisted.
```

## Step 12.4: Stripe Integration
```
Set up Stripe:

1. Create products in Stripe dashboard (Free, Pro Monthly $29, Pro Annual $290)
2. Build webhook handler in FastAPI:
   - customer.subscription.created → set plan='pro'
   - customer.subscription.deleted → set plan='free'
   - invoice.payment_failed → set status='past_due'
   
3. Build upgrade modal in React:
   - Triggered when user hits a Pro feature
   - Shows pricing comparison
   - "Upgrade Now" → Stripe Checkout
   - On return: verify subscription via webhook
   
4. Implement gating logic:
   - Free: 1 project, condo only, single phase, no save
   - Pro: unlimited everything

Test in Stripe test mode: complete a checkout, verify webhook fires,
verify subscription status updates in Supabase.
```

---

# SESSION 13: Final Testing & Deployment

## Session Start Prompt
```
Read CLAUDE.md. Final session: end-to-end testing and deployment prep.
```

## Step 13.1: End-to-End Test
```
Run through the complete user flow:

1. Sign up with a new account
2. Create a new project (defaults should be pre-filled)
3. Change nothing — click through all 8 sections
4. Verify live preview shows valid numbers
5. Click "Generate Model" on Review page
6. Download the Excel file
7. Open the Excel file — verify:
   - All tabs present for Developer role
   - No formula errors
   - Color coding is correct
   - Numbers look reasonable
   - IRR values match preview panel

8. Go back, change some inputs:
   - Asset type → BTR
   - Verify UI switches fields correctly
   - Generate BTR model
   
9. Test all 5 roles — generate and verify tab sets

10. Test edge cases:
    - Minimum inputs (1 unit type, 1 deposit, no financing)
    - Maximum inputs (6 unit types, 5 deposits, all financing enabled, 4 phases)
    - Zero values where allowed
    - Maximum values in all fields

Document any failures.
```

## Step 13.2: Performance Check
```
Verify performance targets:

1. /api/preview response time: must be < 2 seconds
2. /api/generate response time: must be < 15 seconds
3. Frontend: live preview must update within 1 second of input change
4. Frontend: initial page load < 3 seconds

If any are too slow, profile and optimize:
- Preview: cache intermediate calculations
- Generate: parallel tab building if possible
- Frontend: ensure debounce is working, no unnecessary re-renders
```

## Step 13.3: Deployment Prep
```
Prepare for deployment:

Backend (Railway or Render):
1. Create requirements.txt with all Python dependencies
2. Create Procfile: web: uvicorn api.main:app --host 0.0.0.0 --port $PORT
3. Set environment variables: SUPABASE_URL, SUPABASE_KEY, STRIPE_SECRET_KEY,
   STRIPE_WEBHOOK_SECRET, CORS_ORIGINS
4. Test the Docker build locally

Frontend (Vercel):
1. Create .env.production with API URL, Supabase URL, Stripe publishable key
2. Verify build: npm run build
3. Test the production build locally: npx serve -s build
4. Configure Vercel: root directory = frontend, build command, output directory

DNS & SSL:
1. Set up custom domain
2. Verify HTTPS works
3. Update CORS to include production domain
```

---

# DEBUGGING TEMPLATES

Use these when something goes wrong:

### Generic Debug
```
Read CLAUDE.md and [relevant spec file].
Here is the error I'm seeing: [paste error]
The error is in [file name].
Diagnose the issue. Check if it violates any rule in the spec.
Propose a fix before implementing it.
```

### Excel Formula Error
```
Read docs/EXCEL_SPEC.md and docs/DATA_MODEL.md.
The generated Excel file has an error in tab [tab name], cell [cell ref].
The error is: [#REF!, #DIV/0!, wrong value, etc.]
Trace through the formula chain and find the root cause.
Do not guess — show me the formula chain before fixing.
```

### IRR Mismatch
```
Read docs/DATA_MODEL.md IRR calculation section.
The IRR shown in the preview is [X%] but the Excel file shows [Y%].
Trace both calculation paths:
1. Python: show the cash flow array being passed to numpy_financial.irr()
2. Excel: show the cell formula and referenced cells
Find where they diverge.
```

### Waterfall Error
```
Read docs/DATA_MODEL.md "Waterfall Distribution Logic" section.
The waterfall output is wrong. Here's what I expect vs. what I'm getting:
Expected: LP gets $X, GP gets $Y
Actual: LP gets $A, GP gets $B

Walk through each waterfall step manually with the actual numbers:
- Total profit available: $___
- Step 1 (ROC): LP $__, GP $__
- Step 2 (Pref): LP $__, GP $__
- Step 3 (Catch-up): GP $__
- Step 4+ (Tiers): ...

Show your work for each step before fixing the code.
```

### UI Field Not Updating
```
The field [field name] in section [section name] is not updating when I change
[other field]. According to UI_DEFAULTS_VALIDATION.md, changing [other field]
should trigger [expected behavior].

Check:
1. Is the Zustand store updating correctly?
2. Is the component re-rendering when the store changes?
3. Is the useEffect/watcher for the dependent update in place?
```
