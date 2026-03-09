# Task 01: Excel Engine — Python Backend

## Objective
Build the core Python Excel generation engine. This is the heart of the product.
When complete, a single function call `build_model(project_config_json)` should return
a professional `.xlsx` file ready for download.

## Before You Start
Read these files completely before writing any code:
- `CLAUDE.md` (always-on context)
- `docs/ARCHITECTURE.md` (layer model, file structure)
- `docs/DATA_MODEL.md` (all inputs, formulas, calculations)
- `docs/EXCEL_SPEC.md` (tab specs, formatting standards)

## Build Order (complete in this sequence)

### Step 1: Project scaffold
Create the directory structure from `docs/ARCHITECTURE.md`:
```
backend/
├── excel_engine/
│   ├── __init__.py
│   ├── builder.py
│   ├── layers/
│   ├── tabs/
│   ├── formatting/
│   └── utils/
├── api/
│   ├── main.py
│   └── schemas/
└── scripts/
    └── recalc.py
```

Install dependencies: `pip install openpyxl numpy-financial scipy fastapi uvicorn pydantic`

### Step 2: Data schemas (Pydantic)
Build `api/schemas/project.py` with the complete Pydantic models from `docs/DATA_MODEL.md`.
Every field must have a type, default value where appropriate, and a validator where needed.
Test: instantiate a sample project config and confirm it validates.

### Step 3: Utility functions
Build `utils/irr.py`, `utils/draw_curves.py`, `utils/date_utils.py`.
Test each function in isolation with known inputs before proceeding.

IRR test case:
```python
# Known: invest $1M, receive $1.5M after 24 months = ~22.5% annual IRR
cash_flows = [-1000000] + [0]*23 + [1500000]
assert 0.22 < calculate_irr(cash_flows) < 0.23
```

S-curve test case:
```python
draws = s_curve_draws(total_cost=10_000_000, duration_months=24)
assert abs(sum(draws) - 10_000_000) < 1  # must sum to total cost
assert draws[0] < draws[12]  # S-curve: slow start
assert draws[12] > draws[23]  # S-curve: slow finish
```

### Step 4: Layer calculations (pure Python, no Excel yet)
Build each layer as a pure Python function that takes a project config and returns
monthly cash flow arrays. No Excel writing at this stage.

Test with a simple condo project:
- 100 units, $800/SF, 800 SF avg = $640,000/unit
- 24-month construction, $200/SF hard cost, 10,000 SF GFA
- All units sold in month 6, closing month 27
- No financing
- Expected: negative cash flows months 1-24, large positive at month 27

### Step 5: Formatting module
Build `formatting/styles.py` with all cell styles from `docs/EXCEL_SPEC.md`.
Create named style objects for: input_cell, formula_cell, link_cell, header_cell, 
total_cell, warning_cell, section_header.

### Step 6: Tab builders
Build one tab at a time. Start with the simplest tabs and work up to the most complex.

Order:
1. `tab_cover.py` (static, no calculations)
2. `tab_config.py` (inputs only, no formulas)
3. `tab_phase.py` (the most complex — build this carefully)
4. `tab_consolidated.py` (sums phase tabs)
5. `tab_waterfall.py`
6. `tab_sensitivity.py`
7. `tab_dashboard.py` (pulls from all other tabs)
8. `tab_outputs.py`

### Step 7: Main builder
Build `builder.py` that:
1. Takes a project config dict
2. Determines which tabs to build based on user role
3. Calls each tab builder in order
4. Applies global formatting
5. Returns the workbook as a BytesIO stream

### Step 8: FastAPI endpoint
Build `api/main.py` with:
- `POST /api/generate` — accepts project JSON, returns xlsx file
- `POST /api/preview` — accepts project JSON, returns key metrics dict

### Step 9: Formula verification
Run `scripts/recalc.py` on a generated file. Must return `{"status": "success", "total_errors": 0}`.
Fix any errors before proceeding to Task 02.

## Test Project Config (use this to test throughout)
```json
{
  "project": {
    "name": "Test Condo Project",
    "address": "123 Main St",
    "city": "Austin",
    "state": "TX",
    "asset_type": "condo",
    "num_phases": 1,
    "display_units": "thousands",
    "user_role": "developer",
    "model_start_date": "2025-01-01"
  },
  "phases": [{
    "phase_num": 1,
    "unit_mix": [
      {"type": "1br", "count": 50, "avg_sf": 750, "base_price_per_sf": 750, "price_appreciation": 0.03},
      {"type": "2br", "count": 30, "avg_sf": 1100, "base_price_per_sf": 720, "price_appreciation": 0.03},
      {"type": "3br", "count": 20, "avg_sf": 1500, "base_price_per_sf": 700, "price_appreciation": 0.03}
    ],
    "deposit_structure": [
      {"deposit_num": 1, "pct_of_price": 0.05, "months_after_sale": 0},
      {"deposit_num": 2, "pct_of_price": 0.05, "months_after_sale": 6},
      {"deposit_num": 3, "pct_of_price": 0.05, "months_after_sale": 12}
    ],
    "timing": {
      "land_close_date": "2025-01-01",
      "sales_start_date": "2025-03-01",
      "presale_pct_required": 0.70,
      "construction_duration_mo": 24,
      "gap_to_closing_mo": 3,
      "draw_curve_type": "s_curve"
    },
    "costs": {
      "land_cost": 8000000,
      "hard_cost_per_sf": 200,
      "hard_cost_contingency_pct": 0.05,
      "soft_cost_pct": 0.12,
      "developer_fee_pct": 0.04,
      "sales_commission_pct": 0.03,
      "marketing_total": 500000,
      "closing_costs_pct": 0.015,
      "builder_warranty_per_unit": 2000,
      "impact_fees_per_unit": 8000,
      "transfer_tax_pct": 0.01,
      "property_tax_annual": 150000,
      "insurance_annual": 80000,
      "inflation_rate": 0.03
    },
    "financing": {
      "land_loan": {"enabled": true, "ltv": 0.50, "rate": 0.07, "term_mo": 24, "origination_fee": 0.01},
      "construction_loan": {"enabled": true, "ltc": 0.65, "rate": 0.085, "interest_reserve_type": "capitalized", "origination_fee": 0.01},
      "mezz": {"enabled": false},
      "permanent_loan": {"enabled": false}
    }
  }],
  "waterfall": {
    "lp_equity_pct": 0.90,
    "gp_equity_pct": 0.10,
    "return_of_capital_first": true,
    "preferred_return_rate": 0.08,
    "preferred_return_compounding": "annual",
    "gp_catchup_enabled": true,
    "gp_catchup_pct": 0.50,
    "tiers": [
      {"irr_hurdle": 0.12, "em_hurdle": 1.5, "lp_split": 0.80, "gp_split": 0.20},
      {"irr_hurdle": 0.18, "em_hurdle": 2.0, "lp_split": 0.70, "gp_split": 0.30},
      {"irr_hurdle": null, "em_hurdle": null, "lp_split": 0.60, "gp_split": 0.40}
    ]
  },
  "sensitivity": {
    "x_variable": "price_per_sf",
    "x_range": [650, 700, 750, 800, 850],
    "y_variable": "construction_cost_per_sf",
    "y_range": [170, 185, 200, 215, 230],
    "output_metric": "levered_irr"
  }
}
```

## Acceptance Criteria
- [ ] `POST /api/generate` returns a valid .xlsx file in < 15 seconds
- [ ] Generated file opens in Excel with zero errors
- [ ] `scripts/recalc.py` returns `{"status": "success", "total_errors": 0}`
- [ ] IRR values match manual calculation (within 0.1%)
- [ ] All cash flows balance (Sources = Uses)
- [ ] Color coding matches `docs/EXCEL_SPEC.md` spec
- [ ] `POST /api/preview` returns key metrics in < 2 seconds
