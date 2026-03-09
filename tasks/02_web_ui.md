# Task 02: Web UI — React Frontend

## Prerequisites
Task 01 (Excel Engine) must be complete and passing all acceptance criteria.
The `/api/generate` and `/api/preview` endpoints must be running locally.

## Before You Start
Read: `CLAUDE.md`, `docs/PRD.md` (Section 5 — Web UI Structure), `docs/USER_ROLES.md`

## Objective
Build the React web application: landing page, auth, dashboard, multi-step project editor,
and live preview panel. The UI must connect to the Task 01 backend.

## Tech Stack
- React 18 + TypeScript
- Tailwind CSS
- React Hook Form (form state)
- Zustand (global state — project config, user session)
- Recharts (live preview chart)
- Axios (API calls)

## Design Direction
Target aesthetic: **refined institutional finance tool** — think Bloomberg Terminal meets
modern SaaS. Dark navy / white / gold accent palette. Calibri or similar serif-adjacent
display font for headers, clean sans-serif for body. Dense but organized — these users
are comfortable with data-rich interfaces. No playful elements, no gradients, no purple.

## Build Order

### Step 1: Project scaffold
```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/          (buttons, inputs, selects, tabs)
│   │   ├── layout/      (header, sidebar, page wrapper)
│   │   └── editor/      (form sections, preview panel)
│   ├── pages/
│   │   ├── Landing.tsx
│   │   ├── Auth.tsx
│   │   ├── Dashboard.tsx
│   │   ├── Editor.tsx
│   │   └── Preview.tsx
│   ├── store/           (Zustand stores)
│   ├── hooks/           (useProject, usePreview, useAuth)
│   ├── api/             (axios client, endpoint functions)
│   └── types/           (TypeScript interfaces matching DATA_MODEL.md)
```

### Step 2: TypeScript types
Mirror the Pydantic schemas from Task 01 exactly as TypeScript interfaces.
`src/types/project.ts` — this is the single source of truth for the frontend data model.

### Step 3: Multi-step editor form
8 sections with progress indicator:
1. Project Setup
2. Unit Mix & Revenue
3. Timing
4. Costs
5. Financing
6. Equity & Waterfall
7. Sensitivity Settings
8. Review & Generate

Each section is its own component. Use React Hook Form with a shared form context
across all sections. Validate each section before allowing progression.

### Step 4: Live preview panel
Sidebar that stays visible throughout the editor.
Calls `POST /api/preview` on every form change (debounced 500ms).
Displays: Unlevered IRR, LP IRR, Equity Multiple, Net Profit, Profit Margin.
Show a small J-curve sparkline using Recharts.
Show loading skeleton while preview is fetching.

### Step 5: Dashboard (project list)
- Grid of project cards (name, asset type, last modified, phase count)
- "New Project" button → creates blank project in Supabase, navigates to editor
- Each card has: Open, Duplicate, Delete actions
- Empty state with a clear CTA

### Step 6: Download flow
On the Review & Generate page:
- Show a full summary of all inputs (read-only)
- Role selector (confirm or change role before generating)
- "Generate Model" button → calls `POST /api/generate` → triggers file download
- Show progress indicator during generation (spinner + "Building your model...")
- On success: show download confirmation + "Generate Another" option

### Step 7: Landing page
- Hero: clear value proposition headline
- Feature highlights: 4 key features with icons
- Role-based use cases (5 roles, brief description of what each gets)
- Pricing table (Free vs Pro)
- CTA: "Start for Free"

## Acceptance Criteria
- [ ] Complete form can be filled and submitted without errors
- [ ] Live preview updates within 1 second of input change
- [ ] Generated Excel file downloads correctly from the UI
- [ ] Projects save to Supabase and reload correctly
- [ ] All 5 user roles can be selected; description updates accordingly
- [ ] Form validates required fields before allowing section progression
- [ ] Responsive down to 1280px width (desktop/laptop only is fine for V1)
