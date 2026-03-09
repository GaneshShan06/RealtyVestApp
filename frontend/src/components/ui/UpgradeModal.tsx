/**
 * UpgradeModal — pricing comparison modal shown when a free user hits a Pro feature.
 *
 * Usage: render once in App.tsx; trigger via useUpgradeModalStore().open('feature name').
 */
import { useState } from 'react';
import { useUpgradeModalStore } from '../../store/upgradeModalStore';
import { createCheckoutSession  } from '../../api/endpoints';

// ── Feature comparison table ──────────────────────────────────────────────

const FEATURES: { label: string; free: boolean; pro: boolean }[] = [
  { label: 'Generate & download Excel model', free: true,  pro: true  },
  { label: 'Condo (for-sale) asset type',     free: true,  pro: true  },
  { label: 'BTR, Mixed-Use & Townhome types', free: false, pro: true  },
  { label: 'Multi-phase projects (up to 4)',  free: false, pro: true  },
  { label: 'Save & load projects',            free: false, pro: true  },
  { label: 'Unlimited saved projects',        free: false, pro: true  },
  { label: 'All 5 user roles / tab sets',     free: false, pro: true  },
  { label: 'LP/GP waterfall analysis',        free: false, pro: true  },
  { label: 'Sensitivity table (5×5 grid)',    free: false, pro: true  },
];

// ── Component ─────────────────────────────────────────────────────────────

export function UpgradeModal() {
  const { isOpen, trigger, close } = useUpgradeModalStore();
  const [billing,     setBilling]     = useState<'monthly' | 'annual'>('monthly');
  const [isLoading,   setIsLoading]   = useState(false);
  const [error,       setError]       = useState<string | null>(null);

  if (!isOpen) return null;

  async function handleUpgrade() {
    setIsLoading(true);
    setError(null);
    try {
      const { checkout_url } = await createCheckoutSession({
        billing,
        success_url: `${window.location.origin}/dashboard?checkout=success`,
        cancel_url:  `${window.location.origin}/dashboard`,
      });
      window.location.href = checkout_url;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to start checkout. Please try again.';
      setError(msg);
      setIsLoading(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(26,26,46,0.75)' }}
      onClick={(e) => { if (e.target === e.currentTarget) close(); }}
    >
      <div
        className="relative w-full max-w-lg overflow-hidden rounded-2xl shadow-2xl"
        style={{ backgroundColor: '#FFFFFF' }}
      >
        {/* Header */}
        <div
          className="px-8 py-6"
          style={{ backgroundColor: '#1F4981' }}
        >
          <p className="mb-1 text-xs font-semibold uppercase tracking-widest" style={{ color: '#C5A572' }}>
            Pro Feature
          </p>
          <h2 className="text-xl font-bold text-white">
            {trigger ? `"${trigger}" requires Pro` : 'Upgrade to DevModel Pro'}
          </h2>
          <p className="mt-1 text-sm" style={{ color: '#93B4D9' }}>
            Build models for any US multifamily deal — unlimited projects, all asset types.
          </p>
        </div>

        {/* Body */}
        <div className="px-8 py-6">

          {/* Billing toggle */}
          <div className="mb-5 flex items-center gap-3">
            <button
              onClick={() => setBilling('monthly')}
              className="rounded-full px-4 py-1.5 text-sm font-semibold transition-colors"
              style={{
                backgroundColor: billing === 'monthly' ? '#1F4981' : '#F3F4F6',
                color:           billing === 'monthly' ? '#FFFFFF'  : '#6B7280',
              }}
            >
              Monthly — $29/mo
            </button>
            <button
              onClick={() => setBilling('annual')}
              className="flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-semibold transition-colors"
              style={{
                backgroundColor: billing === 'annual' ? '#1F4981' : '#F3F4F6',
                color:           billing === 'annual' ? '#FFFFFF'  : '#6B7280',
              }}
            >
              Annual — $290/yr
              <span
                className="rounded-full px-1.5 py-0.5 text-xs font-bold"
                style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
              >
                Save 17%
              </span>
            </button>
          </div>

          {/* Feature comparison */}
          <div className="mb-5 space-y-2">
            {FEATURES.map((f) => (
              <div key={f.label} className="flex items-center justify-between">
                <span className="text-sm" style={{ color: '#374151' }}>
                  {f.label}
                </span>
                <div className="flex w-24 items-center justify-center gap-6">
                  <span title="Free" style={{ color: f.free ? '#16A34A' : '#D1D5DB', fontSize: 14 }}>
                    {f.free ? '✓' : '—'}
                  </span>
                  <span title="Pro" style={{ color: f.pro ? '#16A34A' : '#D1D5DB', fontSize: 14, fontWeight: 700 }}>
                    {f.pro ? '✓' : '—'}
                  </span>
                </div>
              </div>
            ))}
            {/* Column headers */}
            <div className="flex items-center justify-between border-t pt-2" style={{ borderColor: '#E5E7EB' }}>
              <span className="text-xs font-semibold uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
                Feature
              </span>
              <div className="flex w-24 items-center justify-center gap-6">
                <span className="text-xs font-semibold" style={{ color: '#9CA3AF' }}>Free</span>
                <span className="text-xs font-semibold" style={{ color: '#1F4981' }}>Pro</span>
              </div>
            </div>
          </div>

          {/* Error */}
          {error && (
            <p className="mb-3 rounded-lg px-3 py-2 text-xs" style={{ backgroundColor: '#FEF2F2', color: '#B91C1C' }}>
              {error}
            </p>
          )}

          {/* CTA */}
          <button
            onClick={handleUpgrade}
            disabled={isLoading}
            className="w-full rounded-xl py-3 text-sm font-bold text-white transition-opacity disabled:opacity-60"
            style={{ backgroundColor: '#1F4981' }}
          >
            {isLoading
              ? 'Redirecting to Stripe…'
              : billing === 'annual'
                ? 'Upgrade Now — $290/yr'
                : 'Upgrade Now — $29/mo'}
          </button>

          <button
            onClick={close}
            className="mt-3 w-full text-center text-sm hover:underline"
            style={{ color: '#9CA3AF' }}
          >
            Maybe Later
          </button>
        </div>

        {/* Close button */}
        <button
          onClick={close}
          className="absolute right-4 top-4 flex h-7 w-7 items-center justify-center rounded-full text-white opacity-60 hover:opacity-100"
          aria-label="Close"
        >
          ✕
        </button>
      </div>
    </div>
  );
}
