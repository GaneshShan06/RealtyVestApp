# CLAUDE.md — Multifamily Development Financial Model SaaS

> This file is read automatically by Claude Code at the start of every session.
> It contains the essential context needed to work on this project correctly.
> Do not delete or rename this file.

---

## What This Project Is

A **web-based SaaS** that allows real estate developers, analysts, bankers, and investors to configure a US multifamily development project and download a **professionally formatted, formula-driven Excel financial model** tailored to their role.

Think: "Your Lakeshore Excel model, parameterized for any US project, generated in 60 seconds."

Target users: Sophisticated CRE analysts, developers, PE investors, construction lenders.
Pricing: $20–$50/month subscription.
Market: United States (adapted from a Canadian 2-phase condo development model).

---

## Core Architecture

```
User (Web Form) → Live IRR Preview → "Generate Model" → 
Python Excel Engine → .xlsx download
```

- **Frontend**: React + Tailwind CSS (hosted on Vercel)
- **Backend**: FastAPI (Python) — generates Excel files via openpyxl
- **Auth**: Supabase Auth
- **Database**: Supabase (project save/load)
- **Payments**: Stripe
- **Hosting**: Vercel (frontend) + Railway or Render (backend)

---

## The Financial Model: Layered Cash Flow Architecture

The model is built as a stack of discrete layers. Each layer receives cash flows from the layer below it. This is the core architectural principle — never violate it.

```
LAYER 0 — Project / Asset Level (unlevered monthly cash flows)
LAYER 1 — Unlevered Returns (IRR, EM, profit margin, dev yield)
LAYER 2 — Senior Debt (construction loan + land loan)
LAYER 3 — Mezzanine / Preferred Equity (optional)
LAYER 4 — LP/GP Equity Waterfall (configurable hurdle tiers)
LAYER 5 — Individual Investor Slices (LP, GP, co-invest splits)
```

See `docs/DATA_MODEL.md` for full formula and calculation specs.
See `docs/ARCHITECTURE.md` for system design and data flow.

---

## User Roles

The same underlying model serves all users. Role selection controls which Excel tabs are included in the download and which summary view appears in the web UI.

| Role | Focus | Excel Tabs |
|------|-------|------------|
| Developer / Sponsor | Full project detail, GP promote | All tabs |
| Construction Lender | Loan sizing, draw schedule, repayment | Project Summary, Loan, Draws, Repayment, Stress Test |
| Mezzanine / Debt Fund | Capital stack, coverage, exit | Capital Stack, Mezz Detail, Coverage, Sensitivity |
| LP Investor | LP IRR, equity multiple, J-curve | Project Summary, LP Cash Flows, Waterfall, IRR Bridge |
| Insurance Underwriter | Collateral, replacement cost, peak debt | Cover, Project Summary, Capital Stack |

See `docs/USER_ROLES.md` for full specs.

---

## Asset Types Supported

1. **For-sale condos** — deposit structure, pre-sale trigger for construction, final closing
2. **Build-to-rent (BTR) / apartments** — stabilized NOI, cap rate exit, permanent loan
3. **Mixed-use** — residential + retail/office components
4. **Townhomes / low-rise** — similar to condos but with different cost profiles

---

## Key Product Decisions (Do Not Reverse Without Discussion)

1. **Output is Excel, not a web dashboard** — the downloaded `.xlsx` is the primary product deliverable
2. **Web UI shows a live summary preview only** — full outputs are in the Excel file
3. **User-configurable sensitivity table** — both axes are user-selected from a list of model variables
4. **LP/GP waterfall supports up to 3 hurdle tiers** — both IRR and equity multiple hurdles
5. **Save/load is required for V1** — users iterate on projects; Supabase stores project configs as JSON
6. **Role selector drives tab visibility** — one engine, multiple output views
7. **Monthly cash flow granularity** — all calculations run monthly, quarterly/annual views are rollups
8. **US market only** — no CAD currency, no HST, no Tarion warranty, no Canadian DC rules

---

## US-Specific Settings (vs. Canadian Lakeshore Model)

| Item | Canada (Lakeshore) | US (This Model) |
|------|-------------------|-----------------|
| Sales tax | HST (8.39%) | State sales tax (user input, %) |
| Builder warranty | Tarion (~$1,800/unit) | Builder warranty (user input, $/unit) |
| Development levies | Development Charges | Impact Fees (user input, $/unit) |
| Currency | C$ | USD ($) |
| Financing label | Construction Financing | Construction Loan |
| Transfer tax | Land Transfer Tax | State/County Transfer Tax (user input) |

---

## Excel Output Standards

- **Blue text** — hardcoded user inputs
- **Black text** — all formulas (never hardcode calculated values)
- **Green text** — cross-sheet links
- **Red text** — external links / warnings
- **Yellow background** — key assumptions requiring user attention
- Font: Calibri 10pt body, 12pt headers
- Numbers: `$#,##0;($#,##0);-` for currency, `0.0%` for percentages, `0.0x` for multiples
- Zeros display as `-`
- Negative numbers in parentheses, never with a minus sign

See `docs/EXCEL_SPEC.md` for full tab-by-tab specification.

---

## Build Order

1. `tasks/01_excel_engine.md` — Python Excel generation engine (foundation)
2. `tasks/02_web_ui.md` — React input form + live preview
3. `tasks/03_auth_payments.md` — Supabase auth, project save/load, Stripe

Always complete and test one task fully before starting the next.

---

## Critical Rules for Claude Code

- **Never hardcode calculated values** in Excel cells — always use formulas
- **Never skip the layered model structure** — all financing sits above Layer 0 unlevered cash flows
- **Always run `scripts/recalc.py` after generating Excel files** to verify zero formula errors
- **All monetary values in $000s** unless the user's config specifies $MM
- **All cash flow models are monthly** — never build annual-only models
- **Test IRR calculations** with known inputs before wiring to UI
- When in doubt about a formula or structure, refer to `docs/DATA_MODEL.md`

## New Documentation Files

In addition to the original spec files, the following documents have been added:

| File | Purpose | When to Reference |
|------|---------|-------------------|
| `MARKETING_ROLLOUT.md` | Go-to-market strategy, positioning, launch plan | Landing page copy, brand voice, messaging |
| `UI_DEFAULTS_VALIDATION.md` | Pre-filled defaults, helper text, validation rules for every input field | Every frontend form component |
| `CLAUDE_CODE_BUILD_GUIDE.md` | Session-by-session prompting guide | Start of every Claude Code session |

---

## Critical UX Rules (Always Follow)

### 1. Every Input Has a Valid Default
The `DEFAULT_PROJECT_CONFIG` object (defined in `UI_DEFAULTS_VALIDATION.md`) must be valid from day one. A user who clicks "New Project" → clicks through all 8 sections without changing anything → clicks "Generate" must receive a working, error-free Excel file.

**Test this constantly.** After every change to schemas, defaults, or the engine, run:
```python
from api.schemas.project import ProjectConfig
config = ProjectConfig()  # zero arguments = all defaults
result = build_model(config)
# Must succeed with no errors
```

### 2. Never Show a Raw Error to the User
Every error state must have:
- A human-readable message (not a stack trace)
- A suggestion for what to fix
- A way to get back to a working state (e.g., "Reset to defaults")

### 3. Helper Text on Every Field
No input field should exist without grey subtext below it. The subtext format is:
```
Typical: [range] • [why it matters]
```

### 4. Percentages Are Always Stored as Decimals
- Internal storage: `0.08` (8%)
- Display to user: `8.0%`
- User types: `8` (the UI converts to 0.08)
- Never mix formats — this causes off-by-100x bugs

### 5. Smart Defaults Update Downstream
When a user changes a field that affects other defaults, update those defaults automatically:
- State → Transfer Tax %
- Asset Type → Show/hide fields, swap revenue fields
- Unit Count × Avg SF → Show total GFA
- Construction Duration → Update end date and final closing date
- Sensitivity variable selection → Auto-populate 5 values around base case

### 6. The "Generate" Button Always Works
If the pre-generate checklist passes, the Generate button must produce a valid file. If the engine throws an error despite valid inputs, that's a bug in the engine — never blame the user.

---

## Brand & Design Constants

Use these consistently across all frontend components:

```typescript
// colors.ts
export const COLORS = {
  navy: '#1F4981',
  navyDark: '#152F54',
  white: '#FFFFFF',
  gold: '#C5A572',
  goldLight: '#D4BB8A',
  background: '#F8F9FA',
  textPrimary: '#1A1A2E',
  textSecondary: '#6B7280',
  helperText: '#9CA3AF',
  error: '#DC2626',
  warning: '#F59E0B',
  success: '#16A34A',
  inputBlue: '#0000FF',     // matches Excel blue-text convention
  formulaBlack: '#000000',
  linkGreen: '#008000',
  border: '#E5E7EB',
  rowShading: '#F2F2F2',    // alternating row grey
};

// typography
// Headers: Playfair Display or Source Serif Pro (serif-adjacent)
// Body: DM Sans or Work Sans (clean sans-serif)
// Monospace (for numbers): JetBrains Mono or IBM Plex Mono
```

---

## Naming Conventions (Code)

### Backend (Python)
- Files: `snake_case.py`
- Classes: `PascalCase`
- Functions: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Layer functions: `calculate_layer{N}()`
- Tab builders: `build_{tab_name}_tab()`

### Frontend (React/TypeScript)
- Files: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- Components: `PascalCase`
- Props interfaces: `{ComponentName}Props`
- Hooks: `use{Name}`
- Store slices: `{name}Store`
- Types: match Python schema names exactly (e.g., `ProjectConfig`, `PhaseConfig`)

---

## Testing Checklist (Run After Every Session)

```bash
# Backend
cd backend
python -c "from api.schemas.project import ProjectConfig; print(ProjectConfig().model_dump_json()[:100])"
python -c "from excel_engine.builder import build_model; from api.schemas.project import ProjectConfig; build_model(ProjectConfig())"

# Frontend  
cd frontend
npm run build  # must succeed with no errors
npm run lint   # must pass

# Integration
curl -X POST http://localhost:8000/api/preview -H "Content-Type: application/json" -d '{}' 
# Should return valid metrics JSON

curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{}' -o test.xlsx
# Should produce a valid xlsx file
```
