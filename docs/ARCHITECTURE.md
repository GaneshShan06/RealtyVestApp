# ARCHITECTURE.md — System Design & Data Flow

---

## System Overview

```
┌─────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                      │
│  Landing → Auth → Dashboard → Editor → Preview          │
│  Hosted on Vercel                                        │
└────────────────────────┬────────────────────────────────┘
                         │ REST API (JSON)
┌────────────────────────▼────────────────────────────────┐
│                   BACKEND (FastAPI)                      │
│  /api/generate  → Excel Engine (openpyxl)               │
│  /api/projects  → CRUD (Supabase)                       │
│  /api/preview   → IRR calculations (numpy-financial)    │
│  Hosted on Railway or Render                            │
└────────────────────────┬────────────────────────────────┘
                         │
        ┌────────────────┴────────────────┐
        │                                 │
┌───────▼────────┐              ┌─────────▼──────────┐
│   Supabase     │              │   File Storage     │
│   Auth + DB    │              │   (generated xlsx  │
│   (projects,   │              │   temp storage)    │
│   users)       │              │                    │
└────────────────┘              └────────────────────┘
```

---

## Financial Model: Layered Architecture

This is the core intellectual property of the product. All calculations follow this layer ordering strictly.

### Layer 0: Project / Asset Level (Unlevered)

The base truth. A pure monthly cash flow model with no financing.

**Inputs consumed:**
- Unit mix, pricing, sales schedule
- Construction draw curve
- All cost line items
- Timing assumptions

**Outputs produced:**
- Monthly unlevered free cash flow (UFCF) array
- Total revenue, total costs, gross profit

**Key formula:**
```
UFCF[t] = Revenue[t] - LandCost[t] - HardCosts[t] - SoftCosts[t] 
          - DevFee[t] - Commissions[t] - ClosingCosts[t] 
          - Warranty[t] - ImpactFees[t] - PropertyTax[t] - Insurance[t]
```

### Layer 1: Unlevered Returns

Derived from Layer 0 UFCF array.

- **Unlevered IRR**: `numpy_financial.irr(ufcf_array)`
- **Equity Multiple**: `sum(positive_ufcf) / abs(sum(negative_ufcf))`
- **Profit Margin**: `net_profit / gross_revenue`
- **Development Yield** (BTR): `stabilized_noi / total_cost`

### Layer 2: Senior Debt

Sits above Layer 0. Calculates debt draws, interest accrual, and repayment.

**Land Loan:**
```
loan_balance[t] = loan_amount (at land close date)
interest[t] = loan_balance[t-1] * monthly_rate
repayment[t] = loan_amount (at first construction draw date)
```

**Construction Loan:**
```
draw[t] = min(hard_cost_draw[t], remaining_capacity)
interest_reserve[t] = cumulative_interest (pre-funded or capitalized)
balance[t] = balance[t-1] + draw[t] + capitalized_interest[t]
repayment[t] = balance[t] * (closing_proceeds[t] / total_proceeds_remaining)
```

**Levered Cash Flow to Equity:**
```
LFCF[t] = UFCF[t] + debt_proceeds[t] - debt_repayment[t] - interest_paid[t] - fees[t]
```

### Layer 3: Mezzanine / Preferred Equity

**Mezzanine Debt:**
```
balance[t] = balance[t-1] * (1 + monthly_rate)  # if PIK
           = balance[t-1]                          # if cash pay
interest_paid[t] = balance[t-1] * monthly_rate    # if cash pay
repayment[t] = full balance at exit
```

**Preferred Equity:**
```
preferred_accrued[t] = preferred_balance * preferred_rate / 12
catch_up[t] = max(0, accrued - distributions_to_date)
```

**Residual to Common Equity:**
```
common_lfcf[t] = LFCF[t] - mezz_service[t] - preferred_distributions[t]
```

### Layer 4: LP/GP Waterfall

Applied to the total project profit (not monthly — waterfall is applied at the aggregate level for condo/for-sale, monthly for BTR distributions).

**Waterfall logic (sequential):**
```
Step 1: Return of Capital
  lp_roc = lp_equity_contributed
  gp_roc = gp_equity_contributed
  
Step 2: Preferred Return
  pref_return = (lp_roc + gp_roc) * pref_rate * hold_years  # simple
              or compounded monthly
  
Step 3: GP Catch-up (if enabled)
  gp_catchup = catchup_pct * (pref_return) until GP has received promote share
  
Step 4: Tier 1 Split (up to IRR hurdle 1 / EM hurdle 1)
  lp_t1 = residual * lp_split_t1
  gp_t1 = residual * gp_split_t1
  
Step 5: Tier 2 Split (between hurdle 1 and hurdle 2)
  [same pattern]
  
Step 6: Tier 3 Split (above hurdle 2)
  [same pattern]
```

**IRR calculation for waterfall:**
```
lp_cash_flows = [-lp_equity_contributed, ..., lp_distributions]
lp_irr = numpy_financial.irr(lp_cash_flows)

gp_cash_flows = [-gp_equity_contributed, ..., gp_distributions]  
gp_irr = numpy_financial.irr(gp_cash_flows)
```

### Layer 5: Individual Investor Slices

LP proceeds split among co-investors by contribution percentage.
GP proceeds split between developer and JV partner (if applicable).

---

## Construction Draw Curve

### S-Curve (Default)
Uses a beta distribution to model realistic construction spending:
```python
from scipy.stats import beta as beta_dist

def s_curve_draws(total_cost, duration_months, alpha=2.5, beta=2.5):
    x = [i / duration_months for i in range(1, duration_months + 1)]
    cdf = [beta_dist.cdf(xi, alpha, beta) for xi in x]
    monthly_pct = [cdf[0]] + [cdf[i] - cdf[i-1] for i in range(1, len(cdf))]
    return [total_cost * p for p in monthly_pct]
```

### Linear
Equal draws each month: `draw[t] = total_cost / duration`

### Manual
User provides percentage array (must sum to 100%).

---

## Project Data Model (JSON Schema)

This is the schema stored in Supabase and passed to the Excel engine.

```json
{
  "project": {
    "id": "uuid",
    "user_id": "uuid",
    "name": "string",
    "address": "string",
    "city": "string",
    "state": "string (2-letter)",
    "asset_type": "condo | btr | mixed_use | townhome",
    "num_phases": "integer 1-4",
    "display_units": "$000s | $MM",
    "role": "developer | lender | mezz | lp | underwriter",
    "created_at": "timestamp",
    "updated_at": "timestamp"
  },
  "phases": [
    {
      "phase_num": 1,
      "unit_mix": [...],
      "timing": {...},
      "costs": {...},
      "financing": {...}
    }
  ],
  "waterfall": {...},
  "sensitivity": {...}
}
```

See `docs/DATA_MODEL.md` for the complete nested schema.

---

## API Endpoints

### POST /api/generate
Accepts full project JSON, returns Excel file (binary).
```
Request: { project_config: ProjectSchema }
Response: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
```

### POST /api/preview  
Accepts full project JSON, returns key return metrics only (fast, for live UI update).
```
Request: { project_config: ProjectSchema }
Response: { 
  unlevered_irr: float, 
  levered_irr_lp: float,
  equity_multiple: float,
  total_cost: float,
  net_profit: float,
  profit_margin: float
}
```

### GET/POST/PUT/DELETE /api/projects
Standard CRUD. Auth required. Users can only access their own projects.

---

## Tech Stack Details

### Frontend
- React 18 + TypeScript
- Tailwind CSS
- React Hook Form (form state management)
- Zustand (global state)
- Recharts (live preview charts)
- Axios (API calls)

### Backend
- Python 3.11+
- FastAPI
- openpyxl (Excel generation)
- numpy-financial (IRR, NPV calculations)
- scipy (S-curve construction draws)
- pydantic (request/response validation)
- supabase-py (database client)

### Database (Supabase)
Tables:
- `users` (managed by Supabase Auth)
- `projects` (id, user_id, name, config JSONB, created_at, updated_at)
- `subscriptions` (user_id, stripe_customer_id, plan, status)

### Payments (Stripe)
- Products: Free, Pro ($29/mo), Pro Annual ($290/yr)
- Webhooks: subscription created/updated/cancelled → update Supabase subscriptions table
- Gate: check subscription status before /api/generate calls

---

## Excel Engine: File Structure

The engine (`backend/excel_engine/`) is organized as:

```
backend/
├── excel_engine/
│   ├── __init__.py
│   ├── builder.py          # Main orchestrator
│   ├── layers/
│   │   ├── layer0_project.py
│   │   ├── layer1_unlevered.py
│   │   ├── layer2_senior_debt.py
│   │   ├── layer3_mezz.py
│   │   ├── layer4_waterfall.py
│   │   └── layer5_investors.py
│   ├── tabs/
│   │   ├── tab_cover.py
│   │   ├── tab_dashboard.py
│   │   ├── tab_config.py
│   │   ├── tab_phase.py
│   │   ├── tab_consolidated.py
│   │   ├── tab_waterfall.py
│   │   ├── tab_sensitivity.py
│   │   └── tab_outputs.py
│   ├── formatting/
│   │   ├── styles.py        # Color coding, fonts, number formats
│   │   └── templates.py     # Reusable cell/range formatters
│   └── utils/
│       ├── irr.py
│       ├── draw_curves.py
│       └── date_utils.py
├── api/
│   ├── main.py
│   ├── routes/
│   └── schemas/
└── scripts/
    └── recalc.py            # LibreOffice formula recalculation + error check
```
