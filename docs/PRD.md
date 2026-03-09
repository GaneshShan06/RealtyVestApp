# PRD.md — Product Requirements Document
## US Multifamily Development Financial Model SaaS

Version: 1.0  
Status: V1 Scope Locked  
Last Updated: 2026

---

## 1. Product Vision

A SaaS tool that generates institutional-quality Excel financial models for US multifamily real estate development projects. Users configure their project through a web form, select their stakeholder role, and download a professionally formatted, fully formula-driven Excel workbook tailored to their perspective.

**Core value proposition**: In 60 seconds, produce a model that would take a skilled analyst 2–3 days to build from scratch.

---

## 2. Target Users

**Primary**: Real estate developers, CRE analysts, development associates at firms with 1–50 employees.  
**Secondary**: Construction lenders, mezzanine debt funds, LP investors (family offices, PE funds), insurance underwriters.  
**Sophistication level**: High — users understand IRR, waterfalls, LTC, DSCR, cap rates. No hand-holding needed in the UI.

---

## 3. Business Model

- **Free tier**: 1 project, limited to single-phase condo only, no save/load
- **Pro tier** ($29/mo or $290/yr): Unlimited projects, all asset types, all phases, save/load, all roles
- **Team tier** ($99/mo): Pro + up to 5 users, shared project library (V2)
- **Payments**: Stripe
- **Auth**: Supabase Auth (email/password + Google OAuth)

---

## 4. V1 Feature Scope

### 4.1 Project Configuration
- Project name, address, city, state (US states only)
- Asset type: Condo for-sale | BTR/Apartments | Mixed-use | Townhomes
- Number of phases: 1–4
- Display units: $000s or $MM
- Currency: USD only

### 4.2 Unit Mix & Revenue (per phase)
- Unit types: Studio, 1BR, 2BR, 3BR, Penthouse + 1 custom type
- Per unit type: count, avg SF, base price/SF (condo) or base rent/mo (BTR)
- Annual price/rent appreciation: % per year
- For mixed-use: retail/office SF, NNN rent/SF, cap rate for disposition

### 4.3 Timing (per phase)
- Land close date
- Sales launch date (condos/townhomes)
- % pre-sales required before construction start
- Construction start date (auto-calculated or manual override)
- Construction duration (months)
- Construction completion date (auto)
- Gap before final closing (months)
- Final closing date (auto)
- For BTR: stabilization date, hold period (years), exit/sale date

### 4.4 Cost Assumptions (per phase)
- Land cost ($, total)
- Hard costs ($/SF of GFA)
- Construction contingency (% of hard costs)
- Soft costs (% of hard costs) — architecture, engineering, permits, legal
- FF&E ($/unit, for BTR)
- Developer fee (% of total project cost)
- Sales commissions (% of gross revenue)
- Marketing & model suite ($, total)
- Closing costs — buyer side (% of gross revenue)
- Builder warranty ($/unit)
- Impact fees ($/unit)
- State/county transfer tax (%)
- Property taxes during construction ($/year)
- Insurance during construction ($/year)
- Inflation rate (% per year, applied to hard costs)

### 4.5 Construction Draw Curve
- Options: Linear | S-Curve (default) | Front-loaded | Back-loaded | Manual (enter % per month)
- S-curve uses a parameterized beta distribution

### 4.6 Financing (per phase, each component optional)

**Land Loan**
- Loan amount ($) or LTV (%)
- Interest rate (% per annum)
- Term (months)
- Origination fee (%)
- Repaid from: first construction loan draw

**Construction Loan**
- Max loan amount ($) or LTC (%)
- Interest rate (% per annum, floating: SOFR + spread, or fixed)
- Interest reserve: pre-funded or capitalized
- Origination fee (%)
- Extension option (months, fee %)
- Repaid from: closing proceeds

**Mezzanine / Preferred Equity**
- Structure toggle: Mezzanine Debt | Preferred Equity
- Amount ($)
- Rate (% per annum)
- Payment type: Cash pay | PIK (accrued) | Hybrid
- Repayment priority: after senior, before LP equity

**Permanent / Take-out Loan (BTR only)**
- Loan amount ($) or LTV (%)
- Interest rate (%)
- Amortization (years, or interest-only toggle)
- Origination fee (%)

### 4.7 LP/GP Equity Waterfall
- LP equity contribution ($)
- GP equity contribution ($)
- LP % / GP % split
- Preferred return: % per annum, compounding (annual/monthly toggle)
- Return of capital first: yes/no toggle
- GP catch-up: yes/no, catch-up % 
- Hurdle tiers (up to 3):
  - Tier 1: IRR hurdle %, EM hurdle x, LP/GP split above hurdle
  - Tier 2: IRR hurdle %, EM hurdle x, LP/GP split above hurdle
  - Tier 3: IRR hurdle %, EM hurdle x, LP/GP split above hurdle
- Co-invest tranche (optional): name, amount, preferred return, split

### 4.8 Sensitivity Analysis
- 2D sensitivity table
- User selects X-axis variable from list
- User selects Y-axis variable from list
- User selects output metric (Levered IRR | Unlevered IRR | Equity Multiple | Net Profit | Profit Margin)
- Available variables: Price/SF, Construction Cost/SF, Sales Velocity (% of base), Exit Cap Rate, Interest Rate, LTC %, Land Cost, Soft Cost %

### 4.9 User Role Selection
- Selector on project setup: Developer | Construction Lender | Mezzanine Lender | LP Investor | Insurance Underwriter
- Controls which tabs appear in Excel download
- Controls which summary panels appear in web UI preview

### 4.10 Save / Load
- Projects saved as JSON config to Supabase
- Project list on dashboard (name, asset type, last modified, phase count)
- Duplicate project function
- Delete project function
- No version history in V1 (V2 feature)

---

## 5. Web UI Structure

### Pages
1. **Landing page** — marketing, pricing, sign up CTA
2. **Auth pages** — sign in, sign up, forgot password
3. **Dashboard** — project list, create new project button
4. **Project editor** — multi-step form (sections below)
5. **Preview page** — live summary of key returns, download button

### Project Editor Sections (multi-step, progress indicator)
1. Project Setup (name, location, asset type, phases, role)
2. Unit Mix & Revenue (per phase tabs)
3. Timing (per phase)
4. Costs (per phase)
5. Financing (per phase — each debt layer collapsible)
6. Equity & Waterfall
7. Sensitivity Settings
8. Review & Generate

### Live Preview Panel (sidebar, always visible in editor)
Shows updated on every input change:
- Unlevered IRR
- Levered IRR (LP)
- Equity Multiple
- Total Project Cost
- Net Profit ($)
- Profit Margin (%)

---

## 6. Excel Output Structure

See `docs/EXCEL_SPEC.md` for full tab-by-tab specification.

### Tabs always included
- Cover
- Dashboard (executive summary)
- Config (all assumptions, one place)
- Consolidated Cash Flow

### Tabs by role
See `docs/USER_ROLES.md`

### Tabs per phase (repeated for each active phase)
- Phase [N] — monthly cash flow
- Phase [N] Assumptions

---

## 7. Out of Scope for V1

- 1031 exchange modeling
- LIHTC / tax credit equity
- Opportunity Zone structuring
- IRC §199A / capital gains tax calculation
- More than 4 phases
- White-labeling / custom branding
- Team shared workspaces
- Version history / audit trail
- PDF export
- API access
- Mobile app

---

## 8. Success Metrics (V1 Launch)

- Time to generate first model: < 10 minutes from sign-up
- Excel generation time: < 15 seconds
- Zero formula errors in generated Excel (enforced by recalc.py check)
- MRR target: $5,000 within 90 days of launch
