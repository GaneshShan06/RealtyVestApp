/**
 * Landing page — DevModel Pro
 *
 * Sections:
 *   1. Nav
 *   2. Hero
 *   3. Social proof bar
 *   4. Feature highlights (4)
 *   5. Role-based use cases (5)
 *   6. How it works (3 steps)
 *   7. Pricing (Free vs Pro)
 *   8. Final CTA
 *   9. Footer
 *
 * Copy based on MARKETING_ROLLOUT.md: confident, technical, no-nonsense.
 * Palette: navy / white / gold. No gradients, no purple.
 */
import { useNavigate } from 'react-router-dom';

// ── Primitive helpers ─────────────────────────────────────────────────────

function Divider() {
  return <hr style={{ borderColor: '#E5E7EB', margin: 0 }} />;
}

// ── Nav ───────────────────────────────────────────────────────────────────

function Nav() {
  const navigate = useNavigate();
  return (
    <nav
      className="sticky top-0 z-20 flex items-center justify-between px-6 py-4 sm:px-10"
      style={{ backgroundColor: '#FFFFFF', borderBottom: '1px solid #E5E7EB' }}
    >
      <div className="flex items-center gap-2.5">
        <div
          className="flex h-8 w-8 items-center justify-center rounded-md text-sm font-bold text-white"
          style={{ backgroundColor: '#1F4981' }}
        >
          D
        </div>
        <span className="text-base font-semibold tracking-tight" style={{ color: '#1F4981' }}>
          DevModel Pro
        </span>
      </div>

      <div className="flex items-center gap-4">
        <a href="#pricing" className="hidden text-sm hover:underline sm:block" style={{ color: '#6B7280' }}>
          Pricing
        </a>
        <a href="/auth" className="text-sm hover:underline" style={{ color: '#6B7280' }}>
          Sign In
        </a>
        <button
          onClick={() => navigate('/signup')}
          className="rounded-lg px-4 py-2 text-sm font-semibold text-white"
          style={{ backgroundColor: '#1F4981' }}
        >
          Start for Free →
        </button>
      </div>
    </nav>
  );
}

// ── Hero ──────────────────────────────────────────────────────────────────

function Hero() {
  const navigate = useNavigate();
  return (
    <section
      className="flex flex-col items-center justify-center px-6 py-20 text-center sm:px-10 sm:py-28"
      style={{ backgroundColor: '#1A1A2E' }}
    >
      {/* Eyebrow */}
      <div
        className="mb-4 inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium"
        style={{ backgroundColor: 'rgba(197,165,114,0.15)', color: '#C5A572', border: '1px solid rgba(197,165,114,0.3)' }}
      >
        <span>★</span> Built for US multifamily development
      </div>

      {/* Headline */}
      <h1
        className="mb-4 max-w-3xl text-4xl font-bold leading-tight tracking-tight sm:text-5xl"
        style={{ color: '#FFFFFF', fontFamily: 'Georgia, "Times New Roman", serif' }}
      >
        Institutional-quality Excel models.{' '}
        <span style={{ color: '#C5A572' }}>Generated in 60 seconds.</span>
      </h1>

      {/* Sub-headline */}
      <p
        className="mb-8 max-w-xl text-base leading-relaxed sm:text-lg"
        style={{ color: '#9CA3AF' }}
      >
        Configure any US multifamily deal through a guided form. Download a fully
        formula-driven, role-specific Excel workbook — no locked cells, no black boxes,
        no consultants required.
      </p>

      {/* CTAs */}
      <div className="flex flex-col items-center gap-3 sm:flex-row">
        <button
          onClick={() => navigate('/signup')}
          className="rounded-lg px-8 py-3 text-sm font-semibold"
          style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
        >
          Start for Free →
        </button>
        <a
          href="/sample-model.xlsx"
          download
          className="rounded-lg border px-8 py-3 text-sm font-medium"
          style={{ borderColor: 'rgba(255,255,255,0.2)', color: '#E5E7EB' }}
        >
          See a Sample Model
        </a>
      </div>

      {/* Trust line */}
      <p className="mt-6 text-xs" style={{ color: '#6B7280' }}>
        No credit card required · Free forever on one project
      </p>
    </section>
  );
}

// ── Social proof bar ──────────────────────────────────────────────────────

function SocialProof() {
  const items = [
    'Condo · BTR · Mixed-Use · Townhome',
    'Monthly cash flow granularity',
    'LP/GP waterfall with 3 hurdle tiers',
    'Formula-driven — no locked cells',
    'Role-specific tab visibility',
  ];
  return (
    <div
      className="flex flex-wrap items-center justify-center gap-x-8 gap-y-2 px-6 py-4"
      style={{ backgroundColor: '#F8F9FA', borderBottom: '1px solid #E5E7EB' }}
    >
      {items.map((item, i) => (
        <span key={i} className="flex items-center gap-1.5 text-xs" style={{ color: '#6B7280' }}>
          <span style={{ color: '#16A34A', fontWeight: 700 }}>✓</span>
          {item}
        </span>
      ))}
    </div>
  );
}

// ── Feature highlights ────────────────────────────────────────────────────

const FEATURES = [
  {
    icon:  '📊',
    title: 'Real Excel, Real Formulas',
    body:  'Download a real, auditable .xlsx you own and can modify. Every calculated cell is a transparent Excel formula — blue inputs, black formulas, green links. No locked cells, no black boxes.',
  },
  {
    icon:  '👥',
    title: 'Role-Specific Views',
    body:  'One engine, five outputs. Developers get all tabs. Construction lenders get loan sizing and draw schedules. LP investors get waterfall mechanics and J-curves. Each role gets exactly what they need.',
  },
  {
    icon:  '⚡',
    title: 'Live IRR Preview',
    body:  'The preview panel updates within 1 second of every input change. See levered IRR, LP equity multiple, net profit, and a J-curve sparkline update in real time — before you generate anything.',
  },
  {
    icon:  '🏛️',
    title: 'Institutional Formatting',
    body:  'Industry-standard color coding throughout: blue for inputs, black for formulas, green for cross-sheet links. Calibri 10pt, currency in $#,##0, percentages at 0.0%, multiples at 0.0x. PE-fund quality on day one.',
  },
];

function Features() {
  return (
    <section className="px-6 py-16 sm:px-10 sm:py-20" style={{ backgroundColor: '#FFFFFF' }}>
      <div className="mx-auto max-w-5xl">
        <div className="mb-10 text-center">
          <h2
            className="mb-2 text-2xl font-bold sm:text-3xl"
            style={{ color: '#1A1A2E', fontFamily: 'Georgia, serif' }}
          >
            Everything a sophisticated deal team needs
          </h2>
          <p className="text-sm" style={{ color: '#9CA3AF' }}>
            Built by CRE professionals who got tired of rebuilding models from scratch.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className="flex flex-col gap-3 rounded-xl border p-5"
              style={{ borderColor: '#E5E7EB' }}
            >
              <div
                className="flex h-10 w-10 items-center justify-center rounded-lg text-xl"
                style={{ backgroundColor: '#EEF2F9' }}
              >
                {f.icon}
              </div>
              <h3 className="text-sm font-semibold" style={{ color: '#1A1A2E' }}>{f.title}</h3>
              <p className="text-xs leading-relaxed" style={{ color: '#6B7280' }}>{f.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ── Role use cases ────────────────────────────────────────────────────────

const ROLES = [
  {
    icon:  '🏗️',
    role:  'Developer / Sponsor',
    pain:  'Spending 2–3 days building a new pro forma for every deal',
    value: 'Full model in 60 seconds — all phases, GP promote, sensitivity table, and every Excel tab your LP or lender needs.',
  },
  {
    icon:  '🏦',
    role:  'Construction Lender',
    pain:  'Receiving inconsistent, non-standard developer models',
    value: 'Standardized loan sizing, monthly draw schedule, coverage ratios, and stress test — every time, without rebuilding.',
  },
  {
    icon:  '📈',
    role:  'LP Investor / Family Office',
    pain:  'Underwriting inbound deals one-by-one from scratch',
    value: 'Input any sponsor\'s assumptions and instantly see LP IRR, equity multiple, J-curve, and waterfall mechanics.',
  },
  {
    icon:  '💼',
    role:  'Mezzanine / Debt Fund',
    pain:  'Analyzing capital stack position and coverage under multiple scenarios',
    value: 'Capital stack view, mezz debt service coverage, and sensitivity table showing returns across key assumptions.',
  },
  {
    icon:  '🛡️',
    role:  'CRE Analyst / Associate',
    pain:  'Spending 60–80% of time on model mechanics instead of deal analysis',
    value: 'Build in 60 seconds what takes you 2 days. Focus on the deal, not the spreadsheet plumbing.',
  },
];

function RoleUseCases() {
  return (
    <section className="px-6 py-16 sm:px-10 sm:py-20" style={{ backgroundColor: '#F8F9FA' }}>
      <div className="mx-auto max-w-5xl">
        <div className="mb-10 text-center">
          <h2
            className="mb-2 text-2xl font-bold sm:text-3xl"
            style={{ color: '#1A1A2E', fontFamily: 'Georgia, serif' }}
          >
            Who uses DevModel Pro?
          </h2>
          <p className="text-sm" style={{ color: '#9CA3AF' }}>
            One engine. Five role-specific outputs. Every stakeholder gets exactly what they need.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {ROLES.map((r) => (
            <div
              key={r.role}
              className="flex flex-col gap-3 rounded-xl border bg-white p-5"
              style={{ borderColor: '#E5E7EB' }}
            >
              <div className="flex items-center gap-2.5">
                <span className="text-2xl">{r.icon}</span>
                <span className="text-sm font-semibold" style={{ color: '#1F4981' }}>{r.role}</span>
              </div>
              <div>
                <p className="mb-1.5 text-xs font-medium" style={{ color: '#9CA3AF' }}>
                  Pain:
                </p>
                <p className="text-xs leading-relaxed" style={{ color: '#6B7280' }}>{r.pain}</p>
              </div>
              <div>
                <p className="mb-1.5 text-xs font-medium" style={{ color: '#16A34A' }}>
                  With DevModel Pro:
                </p>
                <p className="text-xs leading-relaxed" style={{ color: '#374151' }}>{r.value}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ── How it works ──────────────────────────────────────────────────────────

const STEPS = [
  {
    n:    '01',
    title: 'Configure your deal',
    body:  'Fill in 8 guided sections: project details, unit mix, timing, costs, financing structure, equity waterfall, and sensitivity parameters. Every field has a pre-filled default — a new project works out of the box.',
  },
  {
    n:    '02',
    title: 'See returns update live',
    body:  'The preview panel shows Levered IRR, LP equity multiple, net profit, and a J-curve as you type. Identify assumptions that move the needle before committing to a generate.',
  },
  {
    n:    '03',
    title: 'Download your Excel model',
    body:  'Click Generate. In 5–15 seconds, download a fully formula-driven .xlsx tailored to your role. Blue inputs, black formulas, green links — every cell auditable, every number traceable.',
  },
];

function HowItWorks() {
  const navigate = useNavigate();
  return (
    <section id="how-it-works" className="px-6 py-16 sm:px-10 sm:py-20" style={{ backgroundColor: '#FFFFFF' }}>
      <div className="mx-auto max-w-4xl">
        <div className="mb-10 text-center">
          <h2
            className="mb-2 text-2xl font-bold sm:text-3xl"
            style={{ color: '#1A1A2E', fontFamily: 'Georgia, serif' }}
          >
            From blank form to Excel model in 3 steps
          </h2>
        </div>

        <div className="flex flex-col gap-0">
          {STEPS.map((step, i) => (
            <div key={step.n} className="flex gap-6">
              {/* Step number + connector */}
              <div className="flex flex-col items-center">
                <div
                  className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full text-sm font-bold text-white"
                  style={{ backgroundColor: '#1F4981' }}
                >
                  {step.n}
                </div>
                {i < STEPS.length - 1 && (
                  <div className="my-2 flex-1" style={{ width: '2px', backgroundColor: '#E5E7EB', minHeight: '32px' }} />
                )}
              </div>

              {/* Content */}
              <div className={i < STEPS.length - 1 ? 'pb-8' : ''}>
                <h3 className="mb-1.5 text-sm font-semibold" style={{ color: '#1A1A2E' }}>
                  {step.title}
                </h3>
                <p className="text-sm leading-relaxed" style={{ color: '#6B7280' }}>
                  {step.body}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-10 text-center">
          <button
            onClick={() => navigate('/signup')}
            className="rounded-lg px-8 py-3 text-sm font-semibold text-white"
            style={{ backgroundColor: '#1F4981' }}
          >
            Start for Free →
          </button>
        </div>
      </div>
    </section>
  );
}

// ── Pricing ───────────────────────────────────────────────────────────────

const FREE_FEATURES = [
  '1 project (condo only)',
  'All 8 input sections',
  'Live IRR preview',
  'Excel download',
  'No save / no account needed',
];

const PRO_FEATURES = [
  'Unlimited projects',
  'All asset types (BTR, mixed-use, townhome)',
  'Save & reload projects',
  'All 5 user roles',
  'Sensitivity analysis table',
  'LP/GP waterfall — up to 3 tiers',
  'Multi-phase projects (up to 4)',
  'Priority support',
];

function Pricing() {
  const navigate = useNavigate();
  return (
    <section id="pricing" className="px-6 py-16 sm:px-10 sm:py-20" style={{ backgroundColor: '#F8F9FA' }}>
      <div className="mx-auto max-w-3xl">
        <div className="mb-10 text-center">
          <h2
            className="mb-2 text-2xl font-bold sm:text-3xl"
            style={{ color: '#1A1A2E', fontFamily: 'Georgia, serif' }}
          >
            Simple, honest pricing
          </h2>
          <p className="text-sm" style={{ color: '#9CA3AF' }}>
            Start for free. Upgrade when a deal is worth your time.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">

          {/* Free */}
          <div
            className="flex flex-col gap-5 rounded-2xl border bg-white p-6"
            style={{ borderColor: '#E5E7EB' }}
          >
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>Free</p>
              <p className="mt-1 text-3xl font-bold" style={{ color: '#1A1A2E' }}>$0</p>
              <p className="mt-0.5 text-sm" style={{ color: '#9CA3AF' }}>forever</p>
            </div>

            <ul className="flex flex-col gap-2">
              {FREE_FEATURES.map((f) => (
                <li key={f} className="flex items-center gap-2 text-sm" style={{ color: '#374151' }}>
                  <span style={{ color: '#16A34A', fontWeight: 700 }}>✓</span>
                  {f}
                </li>
              ))}
            </ul>

            <button
              onClick={() => navigate('/signup')}
              className="mt-auto rounded-lg border py-2.5 text-sm font-semibold"
              style={{ borderColor: '#1F4981', color: '#1F4981' }}
            >
              Start Building →
            </button>
          </div>

          {/* Pro */}
          <div
            className="relative flex flex-col gap-5 rounded-2xl border p-6 text-white"
            style={{ backgroundColor: '#1F4981', borderColor: '#1F4981' }}
          >
            {/* Popular badge */}
            <div
              className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full px-3 py-0.5 text-xs font-semibold"
              style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
            >
              Most Popular
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#93C5FD' }}>Pro</p>
              <div className="mt-1 flex items-baseline gap-1.5">
                <span className="text-3xl font-bold">$29</span>
                <span className="text-sm" style={{ color: '#93C5FD' }}>/month</span>
              </div>
              <p className="mt-0.5 text-sm" style={{ color: '#93C5FD' }}>
                or $290/year — save 17%
              </p>
            </div>

            <ul className="flex flex-col gap-2">
              {PRO_FEATURES.map((f) => (
                <li key={f} className="flex items-center gap-2 text-sm">
                  <span style={{ color: '#C5A572', fontWeight: 700 }}>✓</span>
                  {f}
                </li>
              ))}
            </ul>

            <button
              onClick={() => navigate('/signup')}
              className="mt-auto rounded-lg py-2.5 text-sm font-semibold"
              style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
            >
              Start Pro Free for 14 Days →
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-xs" style={{ color: '#9CA3AF' }}>
          No credit card for Free. Pro trial requires card; cancel anytime.
        </p>
      </div>
    </section>
  );
}

// ── Final CTA ─────────────────────────────────────────────────────────────

function FinalCTA() {
  const navigate = useNavigate();
  return (
    <section
      className="px-6 py-16 text-center sm:px-10 sm:py-20"
      style={{ backgroundColor: '#1A1A2E' }}
    >
      <h2
        className="mb-3 text-2xl font-bold sm:text-3xl"
        style={{ color: '#FFFFFF', fontFamily: 'Georgia, serif' }}
      >
        Stop rebuilding your model for every deal.
      </h2>
      <p className="mb-8 text-sm" style={{ color: '#9CA3AF' }}>
        Configure it once. Download the Excel. Move on to the next deal.
      </p>
      <button
        onClick={() => navigate('/signup')}
        className="rounded-lg px-10 py-3 text-sm font-semibold"
        style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
      >
        Start for Free →
      </button>
    </section>
  );
}

// ── Footer ────────────────────────────────────────────────────────────────

function Footer() {
  return (
    <footer
      className="flex flex-col items-center justify-between gap-4 px-6 py-6 sm:flex-row sm:px-10"
      style={{ backgroundColor: '#1A1A2E', borderTop: '1px solid rgba(255,255,255,0.08)' }}
    >
      <div className="flex items-center gap-2">
        <div
          className="flex h-6 w-6 items-center justify-center rounded text-xs font-bold text-white"
          style={{ backgroundColor: '#1F4981' }}
        >
          D
        </div>
        <span className="text-sm font-semibold" style={{ color: '#9CA3AF' }}>DevModel Pro</span>
      </div>

      <div className="flex gap-6">
        <a href="#pricing" className="text-xs hover:underline" style={{ color: '#6B7280' }}>Pricing</a>
        <a href="/signup"  className="text-xs hover:underline" style={{ color: '#6B7280' }}>Sign Up</a>
        <a href="/login"   className="text-xs hover:underline" style={{ color: '#6B7280' }}>Sign In</a>
        <a href="/dashboard" className="text-xs hover:underline" style={{ color: '#6B7280' }}>Dashboard</a>
      </div>

      <p className="text-xs" style={{ color: '#6B7280' }}>
        © {new Date().getFullYear()} DevModel Pro. US market only.
      </p>
    </footer>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────

export default function Landing() {
  return (
    <div className="min-h-screen font-sans" style={{ backgroundColor: '#FFFFFF' }}>
      <Nav />
      <Hero />
      <SocialProof />
      <Divider />
      <Features />
      <Divider />
      <RoleUseCases />
      <Divider />
      <HowItWorks />
      <Divider />
      <Pricing />
      <FinalCTA />
      <Footer />
    </div>
  );
}
