import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Landing            from './pages/Landing';
import Editor             from './pages/Editor';
import Dashboard          from './pages/Dashboard';
import Auth               from './pages/Auth';
import { ErrorBoundary }  from './components/ErrorBoundary';
import { ToastContainer } from './components/ui/Toast';

function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Routes>
          <Route path="/"          element={<Landing />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/auth"      element={<Auth />} />
          <Route path="/signup"    element={<Auth />} />
          <Route path="/login"     element={<Auth />} />

          {/* Editor — redirect bare /editor to section 1 of a new project */}
          <Route path="/editor" element={<Navigate to="/editor/new/section/1" replace />} />

          {/* Editor — full parameterised route */}
          <Route path="/editor/:projectId/section/:sectionNum" element={<Editor />} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>

      {/* Global toast notifications — outside BrowserRouter so they survive route transitions */}
      <ToastContainer />
    </ErrorBoundary>
  );
}

export default App;
