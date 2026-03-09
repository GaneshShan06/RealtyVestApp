/**
 * src/store/authStore.ts
 *
 * User authentication and subscription state.
 * Populated by Supabase Auth in Task 03.
 * For Task 02 (no auth yet) the store starts in the unauthenticated state,
 * and the UI renders as if logged in for local development.
 *
 * Usage:
 *   const { user, isAuthenticated, plan } = useAuthStore();
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

// ── Types ──────────────────────────────────────────────────────────────────

export type SubscriptionPlan = 'free' | 'pro' | 'enterprise';

export interface User {
  id:           string;
  email:        string;
  display_name: string;
  avatar_url:   string | null;
  created_at:   string;  // ISO date string
}

export interface AuthStore {
  user:             User | null;
  isAuthenticated:  boolean;        // true when user !== null
  plan:             SubscriptionPlan;
  accessToken:      string | null;  // Supabase JWT (Task 03)
  isLoadingAuth:    boolean;        // true while Supabase session is being restored

  setUser:        (user: User | null, token?: string) => void;
  setPlan:        (plan: SubscriptionPlan) => void;
  setLoadingAuth: (loading: boolean) => void;
  signOut:        () => void;
}

// ── Plan feature gates ─────────────────────────────────────────────────────

export const PLAN_LIMITS: Record<SubscriptionPlan, {
  maxProjects:    number;
  maxPhases:      number;
  canExport:      boolean;
  canSaveProjects: boolean;
  label:          string;
}> = {
  free: {
    maxProjects:     1,
    maxPhases:       1,
    canExport:       true,   // free users can generate/download (1 project, condo only)
    canSaveProjects: false,
    label: 'Free',
  },
  pro: {
    maxProjects:    50,
    maxPhases:      4,
    canExport:      true,
    canSaveProjects: true,
    label: 'Pro',
  },
  enterprise: {
    maxProjects:    Infinity,
    maxPhases:      4,
    canExport:      true,
    canSaveProjects: true,
    label: 'Enterprise',
  },
};

/** Returns true if the user's plan allows the given feature. */
export function canDo(
  plan: SubscriptionPlan,
  feature: keyof Omit<(typeof PLAN_LIMITS)[SubscriptionPlan], 'label' | 'maxProjects' | 'maxPhases'>,
): boolean {
  return PLAN_LIMITS[plan][feature] as boolean;
}

// ── Store implementation ───────────────────────────────────────────────────

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      user:            null,
      isAuthenticated: false,
      plan:            'free',
      accessToken:     null,
      isLoadingAuth:   true,   // start true; cleared after Supabase session restore

      setUser: (user, token) =>
        set({
          user,
          isAuthenticated: user !== null,
          accessToken:     token ?? null,
          isLoadingAuth:   false,
        }),

      setPlan: (plan) => set({ plan }),

      setLoadingAuth: (isLoadingAuth) => set({ isLoadingAuth }),

      signOut: () =>
        set({
          user:            null,
          isAuthenticated: false,
          accessToken:     null,
          plan:            'free',
        }),
    }),
    {
      name: 'devmodel-auth',
      // Only persist non-sensitive fields; re-validate token with Supabase on mount
      partialize: (s) => ({
        user: s.user,
        plan: s.plan,
      }),
    },
  ),
);
