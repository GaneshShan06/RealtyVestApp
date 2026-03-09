import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoadingAuth } = useAuthStore();

  if (isLoadingAuth) return null; // App-level loading screen handles this

  if (!isAuthenticated) return <Navigate to="/login" replace />;

  return <>{children}</>;
}
