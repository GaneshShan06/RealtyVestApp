# UI_DEFAULTS_VALIDATION.md — Pre-filled Defaults, Helper Text & Validation Rules

---

## Design Philosophy

Every input field in the editor must satisfy three rules:

1. **Pre-filled with a realistic default** — so a user can click "Generate" immediately and get a valid, sensible model
2. **Helper text (subtext)** — explains what the field is, why it matters, and what range is typical
3. **Validation** — prevents invalid inputs that would break the engine or produce nonsensical results

The goal: a user who has never built a pro forma before can generate a professional model by accepting defaults and changing only the fields they understand. A user who has built 100 models can override everything.

---

## Global UX Patterns

### Default Project Template
When a user clicks "New Project", pre-populate ALL fields with the **Austin Condo Template** below. This represents a realistic 100-unit condo project in a mid-tier US market. Every field has a valid value; the model will generate cleanly with zero changes.

### Helper Text Format
Below each input field, show a single line of grey subtext:
```
[Typical range or explanation] • [Why it matters]
```
Example under "Hard Cost per SF":
```
Typical: $180–$280/SF for wood-frame, $250–$400/SF for concrete • Drives total construction budget
```

### Validation Behavior
- Show inline red text below the field on blur (not on every keystroke)
- Block progression to next section only if a field is invalid
- Never show a generic "invalid input" — always explain what's wrong
- If a calculated field produces a warning (e.g., LTC > 80%), show a yellow warning but allow it

### Smart Defaults That Update
Some defaults should update based on earlier inputs:
- Changing **asset type** to BTR should swap "Price per SF" fields to "Rent per Month" fields
- Changing **state** should update transfer tax default (e.g., TX = 0%, NY = 1.4%)
- Changing **construction duration** should recalculate construction end date and final closing date automatically
- Changing **unit count** or **avg SF** should show the implied total GFA in a read-only helper

### Section Progress Indicator
Show a progress bar with 8 steps. Each step shows a green check when all fields are valid. Allow navigation to any section at any time (don't lock sections), but show warnings on incomplete ones.

---

## Section 1: Project Setup

| Field | Default Value | Helper Text | Validation |
|-------|--------------|-------------|------------|
| Project Name | "New Condo Development" | Give your project a name you'll recognize on the dashboard | Required, max 100 chars |
| Address | "123 Main Street" | Street address of the project site | Required |
| City | "Austin" | City where the project is located | Required |
| State | "TX" | Dropdown of US states • Affects transfer tax and regulatory defaults | Required, valid US state |
| Asset Type | "Condo (For-Sale)" | Condo, BTR/Apartments, Mixed-Use, or Townhome • Changes revenue and exit assumptions | Required, enum |
| Number of Phases | 1 | 1–4 phases • Most projects are single-phase; use 2+ for large master-planned communities | 1–4 integer |
| Display Units | "$000s (Thousands)" | How dollar amounts display in the Excel output | Required, enum |
| User Role | "Developer / Sponsor" | Controls which Excel tabs are included in your download • You can change this before each download | Required, enum |
| Model Start Date | First day of current month | The first month column in your model timeline • Usually the month of land closing | Valid date, not before 2020 |

**Smart behavior**: When state changes, auto-update the transfer tax default in the Costs section per the state lookup table (see appendix).

---

## Section 2: Unit Mix & Revenue

### Unit Mix Table (per phase)
Pre-fill with 3 unit types. Show an "Add Unit Type" button (max 6 types).

| Field | Default (1BR) | Default (2BR) | Default (3BR) | Helper Text | Validation |
|-------|--------------|--------------|--------------|-------------|------------|
| Unit Type | "1 Bedroom" | "2 Bedroom" | "3 Bedroom" | Select from standard types or choose Custom | Required, enum + custom |
| Unit Count | 50 | 30 | 20 | Number of units of this type • Total: 100 units (shown as running total) | Integer ≥ 1 |
| Avg SF per Unit | 750 | 1,100 | 1,500 | Net sellable square footage per unit • Typical: 500–800 (studio/1BR), 900–1,200 (2BR), 1,200–2,000 (3BR) | 200–5,000 SF |
| Base Price per SF | $750 | $720 | $700 | Starting price per sellable SF • Typical: $400–$600 (secondary), $600–$900 (primary), $900–$1,500 (luxury) | $100–$5,000 |
| Price Appreciation | 3.0% | 3.0% | 3.0% | Annual price increase from model start date • Typical: 2–5%/year in growing markets | 0%–15% |

**Calculated display** (read-only, shown in real-time):
- Avg Price per Unit: `count × avg_sf × price_per_sf` → e.g., "$562,500 per unit"
- Total Gross Revenue: sum across all types → e.g., "$67,200,000"
- Total Units: sum of counts → e.g., "100 units"
- Total GSA: sum of (count × avg_sf) → e.g., "82,500 SF"

### Deposit Structure (Condo/Townhome only)
Pre-fill with 3 deposits. Show "Add Deposit" button (max 5).

| Field | Default (Dep 1) | Default (Dep 2) | Default (Dep 3) | Helper Text | Validation |
|-------|-----------------|-----------------|-----------------|-------------|------------|
| Deposit % | 5% | 5% | 5% | Percentage of purchase price collected as deposit • Total deposits shown below | 1%–50% |
| Timing | At sale (0 mo) | 6 months after sale | 12 months after sale | When this deposit is collected relative to the sales agreement date | 0–36 months |

**Calculated display**: "Total deposit coverage: 15% of purchase price"

### BTR-Specific Fields (shown when asset type = BTR)

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Base Rent per Month | $2,200 | Monthly rent per unit at stabilization • Typical: $1,200–$1,800 (secondary), $1,800–$3,000 (primary) | $500–$10,000 |
| Rent Appreciation | 3.0% | Annual rent growth rate • Typical: 2–4% | 0%–10% |
| Vacancy Rate | 5.0% | Stabilized vacancy assumption • Typical: 3–7% for well-located multifamily | 0%–30% |
| Operating Expense Ratio | 40% | OpEx as % of effective gross income • Typical: 35–45% | 20%–70% |
| Exit Cap Rate | 5.0% | Cap rate applied to stabilized NOI to calculate disposition value • Typical: 4.0–6.5% | 2%–12% |
| Disposition Cost | 1.5% | Brokerage and closing costs at sale • Typical: 1.0–2.0% | 0%–5% |

---

## Section 3: Timing

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Land Close Date | Model start date | Date you acquire (or expect to acquire) the land | Required, valid date |
| Sales Start Date | Model start + 2 months | When sales/marketing begins • Typically 1–3 months after land close for condos | After land close date |
| Pre-sale % Required | 70% | Percentage of units that must be sold before construction can start • Typical: 60–80% for lender requirements | 0%–100% |
| Construction Duration | 24 months | Total construction period in months • Typical: 18–24 (wood-frame), 24–36 (concrete high-rise) | 6–60 months |
| Gap to Final Closing | 3 months | Months between construction completion and final unit closings • Typical: 2–4 months for occupancy permits and deficiency holdbacks | 0–12 months |
| Draw Curve Type | "S-Curve" | How construction spending is distributed over time • S-Curve is most realistic (slow start, peak mid-construction, slow finish) | Required, enum |

**Auto-calculated display** (read-only):
- Construction Start Date: calculated from pre-sale trigger
- Construction End Date: start + duration
- Final Closing Date: end + gap
- "Total project timeline: ~33 months from land close to final closing"

**BTR additional fields**:

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Months to Stabilization | 12 | Months after construction to reach stabilized occupancy • Typical: 6–18 months | 3–36 months |
| Hold Period (Years) | 5 | How long you hold the stabilized asset before exit • Typical: 3–7 years | 1–15 years |

---

## Section 4: Costs

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Land Cost | $8,000,000 | Total land acquisition cost • As % of total cost: ~10–20% is typical | $0–$500,000,000 |
| Hard Cost per SF | $200 | Construction cost per gross floor area SF • Typical: $180–$280 (wood-frame), $250–$400 (concrete), $350–$550 (high-rise) | $50–$1,000 |
| Hard Cost Contingency | 5% | Buffer for cost overruns on hard costs • Typical: 3–7% for established contractors | 0%–25% |
| Soft Cost % | 12% | Architecture, engineering, permits, legal as % of hard costs • Typical: 8–15% | 0%–30% |
| Developer Fee | 4% | Developer/sponsor fee as % of total project cost • Typical: 3–5% | 0%–10% |
| Sales Commission | 3% | Real estate brokerage commission as % of gross revenue • Typical: 2–4% for new construction | 0%–8% |
| Marketing Budget | $500,000 | Total marketing and model suite costs • Typical: $3,000–$8,000 per unit | $0–$10,000,000 |
| Closing Costs | 1.5% | Buyer-side closing costs as % of gross revenue • Typical: 1–2% | 0%–5% |
| Builder Warranty | $2,000/unit | Post-construction warranty reserve per unit • Typical: $1,500–$3,000/unit | $0–$20,000 |
| Impact Fees | $8,000/unit | Municipal impact/development fees per unit • Highly variable by jurisdiction: $2,000–$30,000 | $0–$100,000 |
| Transfer Tax | 0% | State/county transfer tax on sale • Varies by state: 0% (TX), 0.4% (FL), 1.4% (NY) | 0%–5% |
| Property Tax (Annual) | $150,000 | Annual property tax during construction • Confirm with local assessor | $0–$5,000,000 |
| Insurance (Annual) | $80,000 | Builder's risk insurance during construction • Typical: $800–$1,200 per unit/year | $0–$5,000,000 |
| Inflation Rate | 3.0% | Annual inflation applied to hard costs over construction period • Typical: 2–5% | 0%–15% |

**Calculated summary** (read-only panel):
- Total Hard Costs: GFA × hard cost/SF × (1 + contingency)
- Total Soft Costs: hard costs × soft cost %
- Total Project Cost: land + hard + soft + dev fee + commissions + marketing + warranty + impact fees
- Cost per Unit: total project cost / total units
- Cost per SF: total project cost / total GSA

---

## Section 5: Financing

Each financing layer is a collapsible card. Show a toggle to enable/disable each one. Disabled layers are greyed out but still show their fields (with defaults) so users can see what they'd configure.

### Land Loan

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Enabled | Yes (toggle on) | Toggle off if paying cash for land | Boolean |
| LTV | 50% | Loan-to-value: loan amount as % of land cost • Typical: 50–65% | 0%–90% |
| Interest Rate | 7.0% | Annual interest rate on land loan • Typical: 6–9% (2024–2026 rates) | 0%–20% |
| Term | 24 months | Loan term in months • Typically matches pre-development + early construction period | 6–60 months |
| Origination Fee | 1.0% | Upfront fee as % of loan amount • Typical: 0.5–1.5% | 0%–5% |

**Calculated display**: "Land loan amount: $4,000,000 (50% of $8,000,000 land cost)"

### Construction Loan

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Enabled | Yes (toggle on) | Toggle off if self-funding construction | Boolean |
| LTC | 65% | Loan-to-cost: max loan as % of total project cost (excluding land) • Typical: 55–70% | 0%–90% |
| Interest Rate | 8.5% | Annual interest rate • Typical: SOFR + 300–450 bps (currently ~8–10%) | 0%–20% |
| Interest Reserve | "Capitalized" | Prefunded: interest reserve included in loan upfront. Capitalized: interest added to balance monthly | Required, enum |
| Origination Fee | 1.0% | Upfront fee as % of max loan commitment • Typical: 0.75–1.5% | 0%–5% |

**Calculated display**: "Max construction loan: $X (65% of $Y total costs)"

### Mezzanine / Preferred Equity

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Enabled | No (toggle off) | Enable if you have a mezz lender or preferred equity provider in the capital stack | Boolean |
| Structure | "Mezzanine Debt" | Mezz Debt: fixed rate, repaid at exit. Preferred Equity: participates in upside, no fixed maturity | Required, enum |
| Amount | $3,000,000 | Total mezz/pref equity commitment • Typically fills the gap between senior debt and sponsor equity | $0–$200,000,000 |
| Rate | 12.0% | Annual coupon/preferred return rate • Typical: 10–15% for mezz, 8–12% for pref equity | 0%–30% |
| Payment Type | "PIK (Accrued)" | Cash Pay: interest paid monthly. PIK: interest accrues and compounds. Hybrid: partial cash, partial PIK | Required, enum |
| Origination Fee | 1.5% | Upfront fee as % of commitment • Typical: 1–2% | 0%–5% |

### Permanent Loan (BTR only)

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| Enabled | Yes (toggle on, BTR only) | Take-out / permanent financing at stabilization | Boolean |
| LTV | 65% | Loan-to-value based on stabilized value • Typical: 60–75% | 0%–85% |
| Interest Rate | 6.0% | Fixed rate on permanent loan • Typical: 5–7% | 0%–15% |
| Amortization | 30 years | Amortization schedule in years (0 = interest only) • Typical: 25–30 years or IO | 0–40 years |
| Origination Fee | 0.5% | Upfront fee • Typical: 0.25–1.0% for agency loans | 0%–3% |

---

## Section 6: Equity & Waterfall

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| LP Equity % | 90% | Limited Partner's share of total equity • Typical: 85–95% | 1%–99% |
| GP Equity % | 10% | General Partner/Sponsor's share of total equity (auto-calculated as 100% - LP%) | Auto-calculated |
| Return of Capital First | Yes (toggle on) | LP and GP receive their invested capital back before any profit split • Standard in most JV structures | Boolean |
| Preferred Return | 8.0% | Annual preferred return rate on invested equity • Typical: 6–10% | 0%–20% |
| Pref Compounding | "Annual" | How the preferred return compounds • Annual is most common; monthly slightly favors the LP | Required, enum |
| GP Catch-up | Yes (toggle on) | After pref is paid, GP receives a larger share of next dollars until they've "caught up" to their promote share | Boolean |
| GP Catch-up % | 50% | % of distributions going to GP during catch-up phase • Typical: 50–100% | 10%–100% |

### Waterfall Tiers
Pre-fill with 3 tiers. Show "Add Tier" (max 3) and "Remove Tier" buttons.

| Field | Tier 1 Default | Tier 2 Default | Tier 3 Default | Helper Text | Validation |
|-------|---------------|---------------|---------------|-------------|------------|
| IRR Hurdle | 12% | 18% | None (residual) | Project IRR threshold to reach this tier • Leave blank for the final catch-all tier | 0%–50% or blank |
| EM Hurdle | 1.5x | 2.0x | None | Equity multiple threshold • Leave blank if using IRR hurdles only | 1.0x–5.0x or blank |
| LP Split | 80% | 70% | 60% | LP's share of distributions in this tier • Decreases in higher tiers to reward GP for outperformance | 1%–99% |
| GP Split | 20% | 30% | 40% | GP's share (auto-calculated as 100% - LP split) | Auto-calculated |

**Helper text below the tier table**: "Waterfall reads top-to-bottom: Tier 1 splits apply until the IRR/EM hurdle is met, then Tier 2 kicks in, and so on. The final tier (no hurdle) catches all remaining profit."

**Calculated display**: "Total equity required: $X | LP equity: $Y | GP equity: $Z"

---

## Section 7: Sensitivity Settings

| Field | Default | Helper Text | Validation |
|-------|---------|-------------|------------|
| X-Axis Variable | "Price per SF" | The variable that changes across columns in the sensitivity table | Required, enum |
| X-Axis Values | 650, 700, 750, 800, 850 | 5 values to test — your base case ($750) should be in the middle | Exactly 5 numeric values |
| Y-Axis Variable | "Construction Cost per SF" | The variable that changes across rows in the sensitivity table | Required, enum, ≠ X-axis |
| Y-Axis Values | 170, 185, 200, 215, 230 | 5 values to test — your base case ($200) should be in the middle | Exactly 5 numeric values |
| Output Metric | "Levered IRR" | The metric displayed in each cell of the 5×5 grid | Required, enum |

**Available variables dropdown**:
- Price per SF (condo/townhome)
- Rent per Month (BTR)
- Construction Cost per SF
- Soft Cost %
- Exit Cap Rate (BTR)
- Construction Loan Rate
- Construction Loan LTC %
- Land Cost ($)
- Developer Fee %
- Sales Commission %

**Available output metrics dropdown**:
- Levered IRR (LP)
- Unlevered IRR
- Equity Multiple
- Net Profit ($)
- Profit Margin (%)

**Smart default**: When the user picks an X or Y variable, auto-populate the 5 values as: base_case × [0.85, 0.925, 1.0, 1.075, 1.15] (i.e., ±15% around the current value, with the base case in the center).

---

## Section 8: Review & Generate

This section shows a read-only summary of ALL inputs organized by section. No editable fields.

**Layout**:
- Left column: all inputs grouped by section with current values
- Right sidebar: live preview panel (same as editor sidebar)
- Bottom: Role selector (confirm role before download) + "Generate Model" button

**Pre-generate checks** (shown as a checklist, all must pass):
- ✅ All required fields are filled
- ✅ Total units > 0
- ✅ Construction duration > 0
- ✅ At least one revenue source configured
- ✅ Model timeline is internally consistent (dates in order)
- ✅ Deposit percentages sum to ≤ 50%
- ✅ LP% + GP% = 100%
- ✅ Waterfall tiers have LP + GP = 100% each

**If any check fails**: show the failed check in red with a "Fix" link that navigates to the relevant section.

---

## State-Based Transfer Tax Defaults

When the user selects a state, auto-fill the transfer tax field:

| State | Default Transfer Tax | Notes |
|-------|---------------------|-------|
| TX | 0.00% | No state transfer tax |
| FL | 0.70% | Documentary stamp tax |
| CA | 0.11% | Varies by county |
| NY | 1.40% | NYC is 1.425–2.625% |
| IL | 0.10% | Chicago adds 1.05% |
| GA | 0.10% | |
| NC | 0.20% | |
| CO | 0.01% | |
| AZ | 0.00% | Flat fee only |
| WA | 1.28% | |
| NJ | 1.00% | |
| PA | 2.00% | Split buyer/seller |
| MA | 0.456% | |
| All others | 0.50% | Conservative estimate — user should verify |

---

## Asset Type Switching Behavior

When the user changes asset type, the following fields should update:

### Condo → BTR
- Hide: Price per SF, Price Appreciation, Deposit Structure, Pre-sale %, Sales Start Date, Gap to Closing, Sales Commission, Closing Costs
- Show: Rent per Month, Rent Appreciation, Vacancy Rate, OpEx Ratio, Exit Cap Rate, Disposition Cost, Months to Stabilization, Hold Period, Permanent Loan section
- Update defaults: Transfer Tax → 0% (no individual unit sales), Marketing → $250,000

### BTR → Condo
- Reverse the above
- Restore condo defaults for all re-shown fields

### Any → Mixed-Use
- Show all Condo fields PLUS: Retail SF, Retail NNN Rent, Retail Cap Rate
- Pre-fill: Retail SF = 5,000, NNN Rent = $30/SF, Cap Rate = 6.5%

---

## Error Prevention Strategies

### 1. Calculated fields are read-only
Users cannot type into fields like "Total Revenue", "Total Project Cost", "Equity Required". These update automatically and are shown in a distinct grey background.

### 2. Date logic is enforced
- Construction End = Construction Start + Duration (auto-calculated, not editable)
- Final Closing = Construction End + Gap (auto-calculated)
- If Sales Start is after Construction Start, show warning: "Sales typically begin before construction to meet pre-sale requirements"

### 3. Financial sanity warnings (yellow, non-blocking)
- LTC > 80%: "High leverage — most lenders cap at 65–75% LTC"
- Hard cost < $120/SF: "Unusually low — verify this reflects your market"
- Hard cost > $500/SF: "Very high — typical for luxury high-rise only"
- IRR < 0%: "Negative returns — check your assumptions"
- Developer fee > 6%: "Above typical range — LP investors may push back"
- Preferred return > 12%: "Above market — typical range is 6–10%"
- Land cost > 30% of total cost: "Land-heavy deal — typical is 10–25%"

### 4. Required field indicators
Show a red asterisk (*) next to required fields. On the Review page, highlight any empty required fields.

### 5. Tooltip on every field
In addition to subtext, every field has a (?) icon that opens a tooltip with:
- Full definition
- Typical market range
- How this input affects the model output
- Example: "If you increase hard cost by $20/SF, total project cost increases by ~$X and IRR decreases by ~Y bps"

---

## Live Preview Panel Specification

The preview panel sits on the right side of the editor and updates on every input change (debounced 500ms).

### Metrics Shown
| Metric | Format | Example |
|--------|--------|---------|
| Unlevered IRR | 0.00% | 18.25% |
| LP IRR | 0.00% | 15.50% |
| Equity Multiple | 0.00x | 1.85x |
| Total Project Cost | $#,##0 | $52,400,000 |
| Net Profit | $#,##0 | $14,800,000 |
| Profit Margin | 0.0% | 22.0% |

### J-Curve Sparkline
Small Recharts area chart showing cumulative equity cash flow over time. Negative area in red, positive in green. X-axis: months. Y-axis: cumulative cash position.

### Loading State
When recalculating: show a pulsing skeleton loader for each metric. Do not show stale values.

### Error State
If the preview calculation fails (e.g., IRR doesn't converge), show "—" for that metric with a tooltip: "Cannot calculate — check your inputs"
