/**
 * EditorShell — 3-column layout for the editor:
 *   [ProgressStepper 224px] | [EditorForm flex-1] | [PreviewPanel 320px]
 */
import { ProgressStepper }         from './ProgressStepper';
import { PreviewPanel }            from '../editor/PreviewPanel';
import { EDITOR_STEPS }            from '../editor/steps';
import type { SectionValidity }    from '../../utils/validation';

interface EditorShellProps {
  currentStep:  number;
  onStepChange: (step: number) => void;
  /** Validation state for each step, index 0 = step 1. */
  validities:   SectionValidity[];
  children:     React.ReactNode;
}

export function EditorShell({ currentStep, onStepChange, validities, children }: EditorShellProps) {
  return (
    <div className="flex min-h-screen" style={{ backgroundColor: '#F8F9FA' }}>

      {/* Left sidebar — ProgressStepper */}
      <aside
        className="sticky top-0 h-screen w-56 flex-shrink-0 overflow-y-auto border-r"
        style={{ backgroundColor: '#FFFFFF', borderColor: '#E5E7EB' }}
      >
        {/* Logo strip */}
        <div className="flex items-center gap-2 border-b px-4 py-3" style={{ borderColor: '#E5E7EB' }}>
          <div
            className="flex h-7 w-7 items-center justify-center rounded-md text-xs font-bold text-white"
            style={{ backgroundColor: '#1F4981' }}
          >
            D
          </div>
          <span className="text-sm font-semibold" style={{ color: '#1F4981' }}>DevModel Pro</span>
        </div>

        <ProgressStepper
          steps={EDITOR_STEPS}
          currentStep={currentStep}
          onStepClick={onStepChange}
          validities={validities}
        />
      </aside>

      {/* Center — form content */}
      <main className="flex-1 overflow-y-auto px-6 py-6">
        {children}
      </main>

      {/* Right sidebar — PreviewPanel */}
      <aside className="w-80 flex-shrink-0 overflow-y-auto px-4 py-4">
        <PreviewPanel />
      </aside>

    </div>
  );
}
