/**
 * ErrorBoundary — React class component that catches render-time crashes.
 *
 * Wrap the top-level app with this to prevent blank screens on unexpected errors.
 * Shows a friendly fallback UI with "Reset to Defaults" and "Reload Page" options.
 */

/* eslint-disable react-refresh/only-export-components */
import { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import { useProjectStore } from '../store/projectStore';

// ── Fallback UI ────────────────────────────────────────────────────────────

function ErrorFallback({
  message,
  onReset,
}: {
  message: string;
  onReset: () => void;
}) {
  function handleReset() {
    useProjectStore.getState().resetConfig();
    onReset();
  }

  return (
    <div
      className="flex min-h-screen flex-col"
      style={{ backgroundColor: '#F8F9FA' }}
    >
      {/* Navy header strip */}
      <div
        className="flex items-center gap-2 px-6 py-4"
        style={{ backgroundColor: '#1F4981' }}
      >
        <div
          className="flex h-7 w-7 items-center justify-center rounded-md text-xs font-bold text-white"
          style={{ backgroundColor: 'rgba(255,255,255,0.15)' }}
        >
          D
        </div>
        <span className="text-sm font-semibold text-white">DevModel Pro</span>
      </div>

      {/* Error card */}
      <div className="flex flex-1 items-center justify-center p-8">
        <div
          className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl"
          style={{ border: '1px solid #E5E7EB' }}
        >
          {/* Icon */}
          <div
            className="mb-4 flex h-12 w-12 items-center justify-center rounded-full"
            style={{ backgroundColor: '#FEE2E2' }}
          >
            <span style={{ color: '#DC2626', fontSize: '22px' }}>✗</span>
          </div>

          <h1 className="mb-2 text-lg font-bold" style={{ color: '#1A1A2E' }}>
            Something went wrong
          </h1>
          <p className="mb-4 text-sm" style={{ color: '#6B7280' }}>
            An unexpected error occurred in the application. Your project configuration
            may be intact — try resetting to defaults or reloading the page.
          </p>

          {/* Error detail (subdued) */}
          {message && (
            <pre
              className="mb-6 overflow-auto rounded-lg p-3 text-xs leading-relaxed"
              style={{
                backgroundColor: '#F8F9FA',
                color: '#9CA3AF',
                fontFamily: 'JetBrains Mono, IBM Plex Mono, monospace',
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-word',
                maxHeight: '120px',
              }}
            >
              {message}
            </pre>
          )}

          {/* Actions */}
          <div className="flex flex-col gap-3">
            <button
              onClick={handleReset}
              className="w-full rounded-lg px-4 py-2.5 text-sm font-semibold text-white"
              style={{ backgroundColor: '#1F4981' }}
            >
              Reset to Defaults
            </button>
            <button
              onClick={() => window.location.reload()}
              className="w-full rounded-lg px-4 py-2.5 text-sm font-medium"
              style={{ backgroundColor: '#F3F4F6', color: '#374151' }}
            >
              Reload Page
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Error boundary class ───────────────────────────────────────────────────

interface Props   { children: ReactNode; }
interface State   { hasError: boolean; message: string; }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: '' };

  static getDerivedStateFromError(err: Error): State {
    return { hasError: true, message: err.message };
  }

  componentDidCatch(err: Error, info: ErrorInfo) {
    console.error('[ErrorBoundary] Uncaught error:', err, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <ErrorFallback
          message={this.state.message}
          onReset={() => this.setState({ hasError: false, message: '' })}
        />
      );
    }
    return this.props.children;
  }
}
