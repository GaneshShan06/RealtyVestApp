# DevModel Pro

> **Generate a professionally formatted, formula-driven Excel financial model for any US multifamily development project — in 60 seconds.**

---

## What It Does

DevModel Pro is a web-based SaaS that lets real estate developers, construction lenders, LP investors, and underwriters configure a multifamily project and download a role-specific Excel model tailored to their needs.

**Target users:** CRE analysts, developers, PE investors, construction lenders
**Market:** United States
**Pricing:** $20–$50/month subscription

---

## Architecture

```
User (Web Form) → Live IRR Preview → "Generate Model" →
Python Excel Engine → .xlsx download
```

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Tailwind CSS v4 (Vite) |
| Backend | FastAPI (Python 3.13) |
| Excel Engine | openpyxl — formula-driven, never hardcoded values |
| Auth (Task 03) | Supabase Auth |
| Database (Task 03) | Supabase (project save/load as JSON) |
| Payments (Task 03) | Stripe |
| Hosting | Vercel (frontend) + Railway/Render (backend) |

---

## Financial Model — Layered Cash Flow Architecture

```
LAYER 0 — Project / Asset Level (unlevered monthly cash flows)
LAYER 1 — Unlevered Returns (IRR, EM, profit margin, dev yield)
LAYER 2 — Senior Debt (construction loan + land loan)
LAYER 3 — Mezzanine / Preferred Equity (optional)
LAYER 4 — LP/GP Equity Waterfall (up to 3 configurable hurdle tiers)
```

All calculations run at **monthly granularity**. Quarterly/annual views are rollups.

---

## Asset Types

| Type | Revenue Model |
|------|--------------|
| For-sale condos | Deposit structure, pre-sale trigger, final closing |
| Build-to-rent (BTR) | Stabilised NOI, cap rate exit, permanent loan |
| Mixed-use | Residential + retail/office components |
| Townhomes / low-rise | Similar to condos, different cost profile |

---

## User Roles

Role selection controls which Excel tabs appear in the download:

| Role | Excel Tabs |
|------|-----------|
| Developer / Sponsor | All 8 tabs |
| Construction Lender | Cover, Config, Consolidated, Sensitivity |
| Mezz / Debt Fund | Cover, Config, Consolidated, Waterfall, Sensitivity |
| LP Investor | Cover, Waterfall, Sensitivity |
| Insurance Underwriter | Cover, Config |

---

## Excel Output Standards

- **Blue text** — hardcoded user inputs
- **Black text** — all formulas (never hardcoded calculated values)
- **Green text** — cross-sheet links
- Font: Calibri 10pt body, 12pt headers
- Numbers: `$#,##0;($#,##0);-` currency · `0.0%` percentages · `0.0x` multiples
- Zeros display as `—`, negatives in parentheses

---

## Project Structure

```
RealtyVestApp/
├── backend/
│   ├── api/
│   │   ├── main.py              # FastAPI app, CORS, global error handler
│   │   ├── routes/
│   │   │   ├── generate.py      # POST /api/generate → .xlsx download
│   │   │   ├── preview.py       # POST /api/preview → metrics JSON (< 2s)
│   │   │   ├── health.py        # GET /api/health
│   │   │   └── projects.py      # CRUD /api/projects (Task 03)
│   │   └── schemas/
│   │       └── project.py       # Pydantic v2 ProjectConfig schema
│   ├── excel_engine/
│   │   ├── builder.py           # build_model() / preview_model() entry points
│   │   ├── layers/              # layer0_project → layer4_waterfall
│   │   ├── tabs/                # tab_cover, tab_config, tab_phase, tab_dashboard,
│   │   │                        # tab_consolidated, tab_waterfall, tab_sensitivity,
│   │   │                        # tab_outputs
│   │   ├── formatting/          # styles.py, templates.py
│   │   └── utils/               # irr.py, draw_curves.py, date_utils.py
│   ├── scripts/
│   │   └── recalc.py            # Post-generation formula verification
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                 # Axios client + typed endpoint wrappers
│   │   ├── components/
│   │   │   ├── editor/          # 8-section form (ProjectSetup → ReviewGenerate)
│   │   │   ├── layout/          # EditorShell, PreviewPanel, ProgressStepper
│   │   │   └── ui/              # Form primitives, Toast, ErrorBoundary
│   │   ├── hooks/               # usePreview, useGenerate
│   │   ├── pages/               # Landing, Editor, Dashboard, Auth
│   │   ├── store/               # projectStore, previewStore, authStore, toastStore
│   │   ├── types/               # ProjectConfig TypeScript types + defaults
│   │   └── utils/               # cn.ts, colors.ts, errorUtils.ts
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   ├── DATA_MODEL.md
│   ├── ARCHITECTURE.md
│   ├── EXCEL_SPEC.md
│   └── USER_ROLES.md
├── tasks/
│   ├── 01_excel_engine.md
│   ├── 02_web_ui.md
│   └── 03_auth_payments.md
└── CLAUDE.md                    # AI assistant context file
```

---

## Getting Started

### Backend

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn api.main:app --reload --port 8000
```

API available at `http://localhost:8000`
Docs at `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App available at `http://localhost:5173`
The Vite dev server proxies `/api/*` → `http://localhost:8000`

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/preview` | Run layers 0–4, return metrics JSON (< 2s) |
| `POST` | `/api/generate` | Full model → `.xlsx` file download |
| `GET` | `/api/health` | Liveness probe |

Both endpoints accept a `ProjectConfig` JSON body. An empty `{}` body uses the **Austin Condo Template** defaults (100 units, Austin TX, 85-month hold).

---

## Build Status

| Component | Status |
|-----------|--------|
| Excel Engine (Task 01) | ✅ Complete — all 8 tabs, layers 0–4 |
| Web UI (Task 02) | ✅ Complete — 8-section editor, live preview, validation |
| Auth + Payments (Task 03) | 🔜 In progress |

---

## Default Project (Austin Condo Template)

The app ships with a fully configured default that produces a working model with zero user input:

- **100 units**: 50×1BR, 30×2BR, 20×3BR in Austin, TX
- **Land**: $8M · **Hard cost**: $200/SF · **Soft cost**: 12%
- **Construction loan**: 65% LTC @ 8.5% (capitalized interest)
- **Land loan**: 50% LTV @ 7%
- **Waterfall**: 90/10 LP/GP · 8% pref · 50% catch-up · 3 hurdle tiers
- **Unlevered IRR**: ~28.6% · **Levered IRR**: ~40.4% · **LP IRR**: ~33.4%

---

## License

Private — all rights reserved. Not licensed for redistribution.
