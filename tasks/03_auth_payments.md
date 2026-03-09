# Task 03: Auth, Save/Load & Payments

## Prerequisites
Tasks 01 and 02 must be complete.

## Before You Start
Read: `CLAUDE.md`, `docs/PRD.md` (Sections 3 — Business Model, 4.10 — Save/Load)

## Objective
Wire up Supabase authentication, project persistence, and Stripe subscription gating.

## Components

### Supabase Auth
- Email/password sign up and sign in
- Google OAuth (optional but recommended)
- Forgot password / reset password flow
- Auth state management via Zustand
- Protected routes (redirect to /login if not authenticated)

### Supabase Database
Tables to create:
```sql
-- Projects table
create table projects (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users not null,
  name text not null,
  config jsonb not null,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Row level security: users can only access their own projects
alter table projects enable row level security;
create policy "Users can CRUD own projects" on projects
  for all using (auth.uid() = user_id);

-- Subscriptions table
create table subscriptions (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users not null unique,
  stripe_customer_id text,
  stripe_subscription_id text,
  plan text default 'free', -- 'free' | 'pro'
  status text default 'active', -- 'active' | 'cancelled' | 'past_due'
  updated_at timestamptz default now()
);
```

### Project Save/Load
- Auto-save every 30 seconds while editor is open
- Manual save button ("Save" in header)
- Project list on dashboard fetched from Supabase
- Load project: fetch config JSON, populate form state
- Duplicate: copy config JSON, save as new project with " (Copy)" suffix
- Delete: confirm dialog, soft delete (set deleted_at timestamp)

### Stripe Integration
**Products to create in Stripe:**
- Free: no charge, 1 project limit
- Pro Monthly: $29/mo
- Pro Annual: $290/yr (save ~17%)

**Gating logic:**
```
Free tier:
  - Max 1 project
  - Condo asset type only
  - Single phase only
  - No save/load (download only)

Pro tier:
  - Unlimited projects
  - All asset types
  - Up to 4 phases
  - Save/load
  - All user roles
  - Sensitivity table
```

**Webhook events to handle:**
- `customer.subscription.created` → set plan = 'pro', status = 'active'
- `customer.subscription.updated` → update plan/status
- `customer.subscription.deleted` → set plan = 'free', status = 'cancelled'
- `invoice.payment_failed` → set status = 'past_due', email user

**Upgrade flow:**
- User hits a Pro feature → show upgrade modal
- Modal shows what Pro includes, pricing, "Upgrade Now" button
- Button redirects to Stripe Checkout
- On success: redirect back to app, Supabase subscription updated via webhook

## Acceptance Criteria
- [ ] User can sign up, log in, log out
- [ ] Projects save automatically and load correctly
- [ ] Free tier correctly blocked from Pro features
- [ ] Stripe checkout flow completes successfully (test mode)
- [ ] Webhook correctly updates subscription status in Supabase
- [ ] Cancelled subscription downgrades user to free tier
