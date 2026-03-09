/**
 * Auth — sign in / sign up / forgot password
 *
 * Three modes toggled by the `mode` local state:
 *   'signin'  — email + password login
 *   'signup'  — email + password registration
 *   'forgot'  — send password-reset email
 *
 * On success, navigates to /dashboard.
 * Supabase session is picked up by the useAuth() listener in App.tsx.
 */
import { useState }        from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { supabase }        from '../lib/supabase';

type Mode = 'signin' | 'signup' | 'forgot';

export default function Auth() {
  const navigate  = useNavigate();
  const location  = useLocation();

  // Start in signup mode when arriving at /signup
  const [mode,      setMode]      = useState<Mode>(location.pathname === '/signup' ? 'signup' : 'signin');
  const [email,     setEmail]     = useState('');
  const [password,  setPassword]  = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error,     setError]     = useState<string | null>(null);
  const [success,   setSuccess]   = useState<string | null>(null);

  function switchMode(next: Mode) {
    setMode(next);
    setError(null);
    setSuccess(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setIsLoading(true);

    try {
      if (mode === 'signin') {
        const { error: err } = await supabase.auth.signInWithPassword({ email, password });
        if (err) throw err;
        navigate('/dashboard');

      } else if (mode === 'signup') {
        const { error: err } = await supabase.auth.signUp({ email, password });
        if (err) throw err;
        setSuccess('Account created! You can now sign in.');
        setPassword('');
        switchMode('signin');

      } else {
        const { error: err } = await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: `${window.location.origin}/auth`,
        });
        if (err) throw err;
        setSuccess('Password reset email sent — check your inbox.');
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Authentication failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }

  const titles: Record<Mode, string> = {
    signin: 'Sign in to DevModel Pro',
    signup: 'Create your account',
    forgot: 'Reset your password',
  };

  const buttonLabels: Record<Mode, string> = {
    signin: 'Sign In',
    signup: 'Create Account',
    forgot: 'Send Reset Email',
  };

  return (
    <div className="flex min-h-screen flex-col" style={{ backgroundColor: '#F8F9FA' }}>

      {/* ── Nav strip ─────────────────────────────────────────── */}
      <div
        className="flex items-center gap-2 px-6 py-4"
        style={{ backgroundColor: '#1F4981' }}
      >
        <a href="/" className="flex items-center gap-2 no-underline">
          <div
            className="flex h-7 w-7 items-center justify-center rounded-md text-xs font-bold text-white"
            style={{ backgroundColor: 'rgba(255,255,255,0.15)' }}
          >
            D
          </div>
          <span className="text-sm font-semibold text-white">DevModel Pro</span>
        </a>
      </div>

      {/* ── Card ──────────────────────────────────────────────── */}
      <div className="flex flex-1 items-center justify-center p-6">
        <div
          className="w-full max-w-sm rounded-2xl bg-white p-8 shadow-xl"
          style={{ border: '1px solid #E5E7EB' }}
        >

          {/* Title */}
          <h1 className="mb-6 text-xl font-bold" style={{ color: '#1A1A2E' }}>
            {titles[mode]}
          </h1>

          {/* Success banner */}
          {success && (
            <div
              className="mb-4 rounded-lg px-3 py-2.5 text-sm"
              style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}
            >
              ✓ {success}
            </div>
          )}

          {/* Error banner */}
          {error && (
            <div
              className="mb-4 rounded-lg px-3 py-2.5 text-sm"
              style={{ backgroundColor: '#FEE2E2', color: '#B91C1C' }}
            >
              {error}
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
                Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoFocus
                placeholder="you@example.com"
                className="h-10 rounded-lg border px-3 text-sm focus:outline-none focus:ring-2"
                style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
              />
            </div>

            {mode !== 'forgot' && (
              <div className="flex flex-col gap-1">
                <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: '#374151' }}>
                  Password
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder={mode === 'signup' ? 'At least 6 characters' : '••••••••'}
                  minLength={6}
                  className="h-10 rounded-lg border px-3 text-sm focus:outline-none focus:ring-2"
                  style={{ borderColor: '#E5E7EB', color: '#1A1A2E' }}
                />
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="mt-1 h-10 w-full rounded-lg text-sm font-semibold text-white disabled:opacity-60"
              style={{ backgroundColor: '#1F4981' }}
            >
              {isLoading ? 'Please wait…' : buttonLabels[mode]}
            </button>
          </form>

          {/* ── Mode switcher links ─────────────────────────────── */}
          <div className="mt-5 flex flex-col gap-2 text-center text-sm">
            {mode === 'signin' && (
              <>
                <button
                  onClick={() => switchMode('forgot')}
                  className="hover:underline"
                  style={{ color: '#6B7280' }}
                >
                  Forgot your password?
                </button>
                <p style={{ color: '#9CA3AF' }}>
                  No account?{' '}
                  <button onClick={() => switchMode('signup')} className="font-medium hover:underline" style={{ color: '#1F4981' }}>
                    Sign up free
                  </button>
                </p>
              </>
            )}

            {mode === 'signup' && (
              <p style={{ color: '#9CA3AF' }}>
                Already have an account?{' '}
                <button onClick={() => switchMode('signin')} className="font-medium hover:underline" style={{ color: '#1F4981' }}>
                  Sign in
                </button>
              </p>
            )}

            {mode === 'forgot' && (
              <button
                onClick={() => switchMode('signin')}
                className="hover:underline"
                style={{ color: '#6B7280' }}
              >
                ← Back to sign in
              </button>
            )}
          </div>
        </div>
      </div>

    </div>
  );
}
