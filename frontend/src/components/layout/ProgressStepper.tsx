import { cn } from '../../utils/cn';
import type { SectionValidity } from '../../utils/validation';

export interface Step {
  id:        number;
  label:     string;
  sublabel?: string;
}

interface ProgressStepperProps {
  steps:       Step[];
  currentStep: number;           // 1-based
  onStepClick: (step: number) => void;
  /** One validity per step, index 0 = step 1. */
  validities:  SectionValidity[];
}

// ── Step indicator circle ──────────────────────────────────────────────────

interface StepIconProps {
  id:        number;
  isCurrent: boolean;
  validity:  SectionValidity;
}

function StepIcon({ id, isCurrent, validity }: StepIconProps) {
  const base = 'flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full text-xs font-bold';

  if (isCurrent) {
    return (
      <div className={base} style={{ backgroundColor: '#1F4981', color: '#FFFFFF' }}>
        {id}
      </div>
    );
  }

  if (validity === 'valid') {
    return (
      <div className={base} style={{ backgroundColor: '#16A34A', color: '#FFFFFF' }}>
        ✓
      </div>
    );
  }

  if (validity === 'partial') {
    return (
      <div
        className={base}
        style={{ backgroundColor: '#FEF9C3', border: '1.5px solid #F59E0B', color: '#92400E' }}
      >
        !
      </div>
    );
  }

  // empty
  return (
    <div className={base} style={{ backgroundColor: '#E5E7EB', color: '#9CA3AF' }}>
      {id}
    </div>
  );
}

// ── Label colour ────────────────────────────────────────────────────────────

function labelColor(isCurrent: boolean, validity: SectionValidity): string {
  if (isCurrent)              return '#1F4981';
  if (validity === 'valid')   return '#374151';
  if (validity === 'partial') return '#92400E';
  return '#9CA3AF';
}

// ── Component ───────────────────────────────────────────────────────────────

export function ProgressStepper({ steps, currentStep, onStepClick, validities }: ProgressStepperProps) {
  return (
    <nav className="flex flex-col gap-1 py-4">
      {steps.map((step) => {
        const isCurrent = step.id === currentStep;
        const validity  = validities[step.id - 1] ?? 'empty';

        return (
          <button
            key={step.id}
            onClick={() => onStepClick(step.id)}
            className={cn(
              'flex items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors',
              isCurrent ? 'bg-blue-50' : 'hover:bg-gray-50',
            )}
          >
            <StepIcon id={step.id} isCurrent={isCurrent} validity={validity} />

            <div className="min-w-0">
              <p
                className="truncate text-xs font-semibold leading-tight"
                style={{ color: labelColor(isCurrent, validity) }}
              >
                {step.label}
              </p>
              {step.sublabel && (
                <p className="truncate text-xs" style={{ color: '#9CA3AF' }}>
                  {step.sublabel}
                </p>
              )}
            </div>
          </button>
        );
      })}
    </nav>
  );
}
