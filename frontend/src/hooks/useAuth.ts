/**
 * useAuth — initialises the Supabase auth listener.
 *
 * Call ONCE at the top of App (inside a function component).
 * Populates authStore with the current user and subscription plan,
 * and listens for sign-in / sign-out events.
 */
import { useEffect } from 'react';
import { supabase }  from '../lib/supabase';
import { useAuthStore } from '../store/authStore';

function userFromSession(u: { id: string; email?: string; user_metadata?: Record<string, string>; created_at: string }) {
  return {
    id:           u.id,
    email:        u.email ?? '',
    display_name: (u.user_metadata?.display_name ?? u.email?.split('@')[0]) || 'User',
    avatar_url:   u.user_metadata?.avatar_url ?? null,
    created_at:   u.created_at,
  };
}

export function useAuth() {
  const { setUser, setPlan, signOut: storeSignOut } = useAuthStore();

  useEffect(() => {
    async function fetchPlan(userId: string) {
      const { data } = await supabase
        .from('subscriptions')
        .select('plan')
        .eq('user_id', userId)
        .maybeSingle();
      if (data?.plan) setPlan(data.plan);
    }

    // ── 1. Restore existing session ───────────────────────────────
    supabase.auth.getSession().then(async ({ data: { session } }) => {
      if (session?.user) {
        setUser(userFromSession(session.user), session.access_token);
        await fetchPlan(session.user.id);
      } else {
        setUser(null);
      }
    });

    // ── 2. Listen for auth changes ────────────────────────────────
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      async (_event, session) => {
        if (session?.user) {
          setUser(userFromSession(session.user), session.access_token);
          await fetchPlan(session.user.id);
        } else {
          storeSignOut();
        }
      },
    );

    return () => subscription.unsubscribe();
  }, [setUser, setPlan, storeSignOut]);
}
