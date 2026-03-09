import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { lazy, Suspense }  from 'react';
import { ErrorBoundary }  from './components/ErrorBoundary';
import { ProtectedRoute } from './components/ProtectedRoute';
import { ToastContainer } from './components/ui/Toast';
import { UpgradeModal }  from './components/ui/UpgradeModal';
import { useAuth }        from './hooks/useAuth';
import { useAuthStore }   from './store/authStore';

const Landing   = lazy(() => import('./pages/Landing'));
const Editor    = lazy(() => import('./pages/Editor'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Auth      = lazy(() => import('./pages/Auth'));

// ── Auth loading screen ───────────────────────────────────────────────────

function AuthLoadingScreen() {
  return (
    <div className="flex min-h-screen items-center justify-center" style={{ backgroundColor: '#F8F9FA' }}>
      <div className="flex flex-col items-center gap-4">
        <div
          className="flex h-12 w-12 items-center justify-center rounded-xl text-lg font-bold text-white"
          style={{ backgroundColor: '#1F4981' }}
        >
          D
        </div>
        <p className="text-sm" style={{ color: '#9CA3AF' }}>Loading…</p>
      </div>
    </div>
  );
}

// ── Inner app — owns auth init hook ──────────────────────────────────────

function AppInner() {
  useAuth(); // initialise Supabase session listener, populates authStore
  const isLoadingAuth = useAuthStore((s) => s.isLoadingAuth);

  if (isLoadingAuth) return <AuthLoadingScreen />;

  return (
    <BrowserRouter>
      <Suspense fallback={<AuthLoadingScreen />}>
        <Routes>
          {/* Public */}
          <Route path="/"       element={<Landing />} />
          <Route path="/auth"   element={<Auth />} />
          <Route path="/signup" element={<Auth />} />
          <Route path="/login"  element={<Auth />} />

          {/* Protected */}
          <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />

          <Route
            path="/editor"
            element={<ProtectedRoute><Navigate to="/editor/new/section/1" replace /></ProtectedRoute>}
          />
          <Route
            path="/editor/:projectId/section/:sectionNum"
            element={<ProtectedRoute><Editor /></ProtectedRoute>}
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

// ── Root ──────────────────────────────────────────────────────────────────

function App() {
  return (
    <ErrorBoundary>
      <AppInner />
      {/* Global overlays — outside BrowserRouter so they survive route transitions */}
      <ToastContainer />
      <UpgradeModal />
    </ErrorBoundary>
  );
}

export default App;
