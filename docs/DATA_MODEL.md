# DATA_MODEL.md — Inputs, Calculations & Formula Specifications

---

## Naming Conventions

- All monetary values stored internally in **full dollars** (e.g., 1000000 not 1000)
- Display in Excel as $000s or $MM based on user config
- All rates stored as **decimals** (e.g., 0.08 for 8%)
- All dates stored as **Python date objects**, displayed in Excel as MM/DD/YYYY
- Monthly index `t` starts at 0 (model start date) and runs to model end

---

## Complete Input Schema

### Project Level
```
project_name          str
project_address       str
city                  str
state                 str (2-letter US state code)
asset_type            enum: condo | btr | mixed_use | townhome
num_phases            int: 1-4
display_units         enum: thousands | millions
user_role             enum: developer | lender | mezz | lp | underwriter
model_start_date      date (first month of model timeline)
```

### Per-Phase: Unit Mix
```
units[]:
  type                enum: studio | 1br | 2br | 3br | penthouse | custom
  custom_name         str (if type == custom)
  count               int
  avg_sf              float (net sellable / rentable SF per unit)
  
  # For condo/townhome:
  base_price_per_sf   float ($)
  price_appreciation  float (% per annum, applied from model_start_date)
  
  # For BTR:
  base_rent_per_mo    float ($)
  rent_appreciation   float (% per annum)
  vacancy_rate        float (% of gross potential rent)
  
  # For mixed-use retail/office component:
  retail_sf           float
  retail_nnn_rent     float ($ per SF per annum)
  retail_cap_rate     float (for disposition value)

deposit_structure[]:   # Condo/townhome only
  deposit_num         int (1, 2, 3...)
  pct_of_price        float (e.g. 0.05 for 5%)
  months_after_sale   int (when deposit is collected)
```

### Per-Phase: Timing
```
land_close_date             date
sales_start_date            date    # condo/townhome
presale_pct_required        float   # % units sold to trigger construction (e.g. 0.70)
construction_start_date     date    # auto-calculated or manual override
construction_duration_mo    int
construction_end_date       date    # auto-calculated
gap_to_closing_mo           int     # months between construction end and final closing
final_closing_date          date    # auto-calculated

# BTR only:
stabilization_date          date
hold_period_years           float
exit_sale_date              date    # auto-calculated

# Draw curve:
draw_curve_type     enum: s_curve | linear | front_loaded | back_loaded | manual
draw_curve_manual   float[] # array of percentages summing to 1.0 (if manual)
```

### Per-Phase: Costs
```
land_cost                   float ($)
hard_cost_per_sf            float ($ per GFA SF)
hard_cost_contingency_pct   float (% of hard costs)
soft_cost_pct               float (% of hard costs)
ffe_per_unit                float ($ per unit, BTR only)
developer_fee_pct           float (% of total project cost)
sales_commission_pct        float (% of gross revenue)
marketing_total             float ($ lump sum)
closing_costs_pct           float (% of gross revenue, buyer-side)
builder_warranty_per_unit   float ($)
impact_fees_per_unit        float ($)
transfer_tax_pct            float (% of gross revenue)
property_tax_annual         float ($ per year during construction)
insurance_annual            float ($ per year during construction)
inflation_rate              float (% per annum applied to hard costs)

# Soft cost timing: front-loaded (60% pre-construction, 40% during)
# Developer fee timing: earned pro-rata over construction period
# Commissions: paid at final closing
# Warranty + impact fees: paid at final closing
```

### Per-Phase: Financing

**Land Loan:**
```
land_loan_enabled           bool
land_loan_amount            float ($) OR
land_loan_ltv               float (% of land cost, alternative input)
land_loan_rate              float (% per annum)
land_loan_term_mo           int
land_loan_origination_fee   float (% of loan amount)
land_loan_repaid_at         enum: first_construction_draw | construction_start | manual_date
```

**Construction Loan:**
```
construction_loan_enabled   bool
construction_loan_ltc       float (% of total project cost)
construction_loan_rate_type enum: fixed | floating
construction_loan_rate      float (% per annum, or spread over SOFR)
sofr_rate                   float (current SOFR, if floating)
interest_reserve_type       enum: prefunded | capitalized
origination_fee_pct         float
extension_option_mo         int
extension_fee_pct           float
```

**Mezzanine / Preferred Equity:**
```
mezz_enabled                bool
mezz_structure              enum: mezz_debt | preferred_equity
mezz_amount                 float ($)
mezz_rate                   float (% per annum)
mezz_payment_type           enum: cash_pay | pik | hybrid
mezz_cash_pay_pct           float (0.0-1.0, for hybrid)
mezz_origination_fee        float (%)
```

**Permanent Loan (BTR):**
```
permanent_loan_enabled      bool
permanent_loan_ltv          float (%)
permanent_loan_rate         float (% per annum)
permanent_loan_amort_years  int (0 = interest only)
permanent_loan_origination  float (%)
```

### Waterfall
```
lp_equity_pct               float (LP's % of equity)
gp_equity_pct               float (GP's % of equity — must sum to 1.0 with LP)
lp_equity_amount            float ($, auto-calculated from total equity need)
gp_equity_amount            float ($)

return_of_capital_first     bool
preferred_return_rate       float (% per annum)
preferred_return_compounding enum: annual | monthly
gp_catchup_enabled          bool
gp_catchup_pct              float (% of distributions going to GP in catch-up)

# Up to 3 hurdle tiers:
tiers[]:
  irr_hurdle                float (e.g. 0.12 for 12% — use null if no IRR hurdle)
  em_hurdle                 float (e.g. 1.8 for 1.8x — use null if no EM hurdle)
  lp_split                  float (e.g. 0.80 for 80%)
  gp_split                  float (e.g. 0.20 for 20%)
  
# Trigger logic: tier activates when BOTH hurdles (if set) are exceeded
# If only one hurdle is set, only that one triggers

coinvest_enabled            bool
coinvest_name               str
coinvest_amount             float ($)
coinvest_preferred_return   float
coinvest_split_pct          float (% of LP distributions)
```

### Sensitivity Analysis
```
sensitivity_x_variable      enum: (see variable list below)
sensitivity_x_range         float[] (5 values, e.g. [550, 575, 600, 625, 650])
sensitivity_y_variable      enum: (see variable list below)
sensitivity_y_range         float[] (5 values)
sensitivity_output_metric   enum: levered_irr | unlevered_irr | equity_multiple | net_profit | profit_margin

# Available variables:
# price_per_sf, rent_per_sf, construction_cost_per_sf, soft_cost_pct,
# sales_velocity_pct, exit_cap_rate, construction_loan_rate,
# construction_loan_ltc, land_cost, developer_fee_pct
```

---

## Key Calculated Fields

### Total GFA (Gross Floor Area)
```
total_gfa = sum(unit.count * unit.avg_sf for all units) / efficiency_ratio
efficiency_ratio = 0.85  # default (GSA/GFA), user can override
```

### Total Revenue (Condo)
```
unit_price[u][t] = unit.base_price_per_sf * unit.avg_sf * (1 + appreciation)^(years_from_start)
gross_revenue = sum(units_sold[u][t] * unit_price[u][t])
net_revenue = gross_revenue - commissions - closing_costs - transfer_tax
```

### Total Revenue (BTR — Stabilized NOI Method)
```
gross_potential_rent = sum(unit.count * unit.base_rent * 12) * (1 + rent_appreciation)^years
effective_gross_income = gross_potential_rent * (1 - vacancy_rate)
noi = egi - operating_expenses  # opex typically 35-45% of EGI
exit_value = noi / exit_cap_rate
net_sale_proceeds = exit_value * (1 - disposition_cost_pct)  # typically 1.5%
```

### Total Hard Costs
```
hard_costs_base = total_gfa * hard_cost_per_sf
inflation_factor[t] = (1 + inflation_rate)^(months_elapsed/12)
hard_costs_inflated[t] = draw_curve[t] * hard_costs_base * inflation_factor[t]
contingency[t] = hard_costs_inflated[t] * contingency_pct
total_hard_costs[t] = hard_costs_inflated[t] + contingency[t]
```

### Total Soft Costs
```
total_soft_costs = hard_costs_base * soft_cost_pct
soft_timing: 60% in months before construction start, 40% during construction (pro-rata)
```

### Construction Loan Interest (Capitalized)
```
For each month t in construction period:
  drawn_balance[t] = drawn_balance[t-1] + draw[t]
  interest[t] = drawn_balance[t-1] * (construction_loan_rate / 12)
  # If capitalized: add to loan balance
  # If cash pay: flows through as cost in Layer 0
  total_balance[t] = drawn_balance[t] + cumulative_capitalized_interest[t]
```

### IRR Calculation
```python
import numpy_financial as npf

def calculate_irr(cash_flows: list[float]) -> float:
    """
    cash_flows: list of monthly cash flows
    First value(s) are negative (equity invested), later values positive (distributions)
    Returns annual IRR
    """
    monthly_irr = npf.irr(cash_flows)
    if monthly_irr is None or np.isnan(monthly_irr):
        return None
    annual_irr = (1 + monthly_irr) ** 12 - 1
    return annual_irr
```

### Equity Multiple
```python
def equity_multiple(cash_flows: list[float]) -> float:
    invested = abs(sum(cf for cf in cash_flows if cf < 0))
    returned = sum(cf for cf in cash_flows if cf > 0)
    return returned / invested if invested > 0 else 0
```

---

## Waterfall Distribution Logic (Detailed)

```python
def calculate_waterfall(total_profit, lp_invested, gp_invested, config):
    remaining = total_profit
    lp_dist = 0
    gp_dist = 0
    
    # Step 1: Return of Capital
    if config.return_of_capital_first:
        lp_dist += lp_invested
        gp_dist += gp_invested
        remaining -= (lp_invested + gp_invested)
    
    # Step 2: Preferred Return
    pref_amount = (lp_invested + gp_invested) * config.preferred_return_rate * hold_years
    lp_pref = pref_amount * (lp_invested / (lp_invested + gp_invested))
    gp_pref = pref_amount * (gp_invested / (lp_invested + gp_invested))
    lp_dist += min(lp_pref, remaining * lp_equity_pct)
    gp_dist += min(gp_pref, remaining * gp_equity_pct)
    remaining -= min(pref_amount, remaining)
    
    # Step 3: GP Catch-up
    if config.gp_catchup_enabled:
        catchup_target = gp_dist_target  # GP should have received this % of total profit
        catchup_needed = max(0, catchup_target - gp_dist)
        catchup_paid = min(catchup_needed, remaining * config.gp_catchup_pct)
        gp_dist += catchup_paid
        remaining -= catchup_paid
    
    # Step 4+: Tiered Splits
    for tier in config.tiers:
        # Calculate how much profit falls in this tier band
        # Apply LP/GP split for this band
        tier_profit = calculate_tier_band(remaining, tier, lp_cash_flows, gp_cash_flows)
        lp_dist += tier_profit * tier.lp_split
        gp_dist += tier_profit * tier.gp_split
        remaining -= tier_profit
    
    return lp_dist, gp_dist
```
