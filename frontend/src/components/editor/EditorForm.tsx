/**
 * EditorForm — 8-step form orchestrator.
 *
 * Navigation: /editor/:projectId/section/:sectionNum
 *   - projectId = 'new' until first save; becomes a Supabase UUID after creation.
 *   - sectionNum = 1-8 (URL param, not local state)
 *
 * Save behaviour:
 *   - Manual "Save" button: creates or updates the project via API.
 *   - Auto-save: every 30 s when projectId is a real UUID and isDirty is true.
 */
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams }      from 'react-router-dom';
import { useProjectStore }             from '../../store/projectStore';
import { useAuthStore, PLAN_LIMITS }   from '../../store/authStore';
import { useUpgradeModalStore }        from '../../store/upgradeModalStore';
import { validateAllSections }         from '../../utils/validation';
import { createProject, updateProject } from '../../api/endpoints';
import { EditorShell }    from '../layout/EditorShell';
import { EDITOR_STEPS }  from './steps';

import { ProjectSetup }          from './ProjectSetup';
import { UnitMixRevenue }        from './UnitMixRevenue';
import { Timing }                from './Timing';
import { Costs }                 from './Costs';
import { Financing }             from './Financing';
import { WaterfallEquity }       from './WaterfallEquity';
import { SensitivitySettings }   from './SensitivitySettings';
import { ReviewGenerate }        from './ReviewGenerate';

function renderSection(step: number) {
  switch (step) {
    case 1: return <ProjectSetup />;
    case 2: return <UnitMixRevenue />;
    case 3: return <Timing />;
    case 4: return <Costs />;
    case 5: return <Financing />;
    case 6: return <WaterfallEquity />;
    case 7: return <SensitivitySettings />;
    case 8: return <ReviewGenerate />;
    default: return null;
  }
}

export function EditorForm() {
  const navigate   = useNavigate();
  const { projectId = 'new', sectionNum } = useParams<{ projectId: string; sectionNum: string }>();
  const step       = Math.max(1, Math.min(8, Number(sectionNum) || 1));

  const { config, isDirty, markSaved } = useProjectStore();
  const validities = validateAllSections(config);

  const plan        = useAuthStore((s) => s.plan);
  const canSave     = PLAN_LIMITS[plan].canSaveProjects;
  const openUpgrade = useUpgradeModalStore((s) => s.open);

  const [isSaving,   setIsSaving]   = useState(false);
  const [justSaved,  setJustSaved]  = useState(false);

  // Keep a ref to current projectId so auto-save always reads the latest value
  const projectIdRef = useRef(projectId);
  useEffect(() => { projectIdRef.current = projectId; }, [projectId]);

  function goTo(nextStep: number) {
    navigate(`/editor/${projectIdRef.current}/section/${nextStep}`);
  }

  // ── Manual save ───────────────────────────────────────────────────────────

  async function handleSave() {
    if (!canSave) {
      openUpgrade('save projects');
      return;
    }
    const currentId = projectIdRef.current;
    setIsSaving(true);
    try {
      if (currentId === 'new') {
        const project = await createProject(config);
        markSaved();
        navigate(`/editor/${project.id}/section/${step}`, { replace: true });
      } else {
        await updateProject(currentId, config);
        markSaved();
      }
      setJustSaved(true);
      setTimeout(() => setJustSaved(false), 2000);
    } catch {
      // Errors surface via the network-error toast from the axios interceptor
    } finally {
      setIsSaving(false);
    }
  }

  // ── Auto-save every 30 s ──────────────────────────────────────────────────

  useEffect(() => {
    const timer = setInterval(async () => {
      const id = projectIdRef.current;
      if (id === 'new') return;
      const { config: cfg, isDirty: dirty, markSaved: ms } = useProjectStore.getState();
      if (!PLAN_LIMITS[useAuthStore.getState().plan].canSaveProjects) return;
      if (!dirty) return;
      try {
        await updateProject(id, cfg);
        ms();
        setJustSaved(true);
        setTimeout(() => setJustSaved(false), 2000);
      } catch {
        // silently ignore auto-save failures; user can manually save
      }
    }, 30_000);

    return () => clearInterval(timer);
  }, []); // run once on mount

  const stepTitle    = EDITOR_STEPS.find((s) => s.id === step)?.label    ?? '';
  const stepSubtitle = EDITOR_STEPS.find((s) => s.id === step)?.sublabel ?? '';

  return (
    <EditorShell currentStep={step} onStepChange={goTo} validities={validities}>

      {/* Step header */}
      <div className="mb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-widest" style={{ color: '#9CA3AF' }}>
              Step {step} of 8
            </p>
            <h1 className="mt-0.5 text-xl font-semibold leading-snug" style={{ color: '#1A1A2E' }}>
              {stepTitle}
            </h1>
            {stepSubtitle && (
              <p className="mt-0.5 text-sm" style={{ color: '#6B7280' }}>{stepSubtitle}</p>
            )}
          </div>

          <div className="flex items-center gap-2 flex-shrink-0 pt-1">
            {/* Back to dashboard */}
            <a
              href="/dashboard"
              className="flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium hover:bg-gray-50"
              style={{ borderColor: '#E5E7EB', color: '#6B7280' }}
            >
              ← Dashboard
            </a>

            {/* Validity badge */}
            {(() => {
              const v = validities[step - 1];
              if (v === 'valid')   return <ValidBadge />;
              if (v === 'partial') return <PartialBadge />;
              return null;
            })()}

            {/* Save indicator */}
            {isSaving ? (
              <span className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-white opacity-70"
                style={{ backgroundColor: '#1F4981' }}>
                Saving…
              </span>
            ) : justSaved ? (
              <span className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold"
                style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}>
                ✓ Saved
              </span>
            ) : isDirty ? (
              <button
                onClick={handleSave}
                className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-white"
                style={{ backgroundColor: '#1F4981' }}
              >
                Save
              </button>
            ) : null}
          </div>
        </div>

        {/* Linear progress bar */}
        <div className="mt-4 h-1 w-full overflow-hidden rounded-full" style={{ backgroundColor: '#E5E7EB' }}>
          <div
            className="h-full rounded-full transition-all duration-300"
            style={{ width: `${(step / 8) * 100}%`, backgroundColor: '#1F4981' }}
          />
        </div>
      </div>

      {/* Section content */}
      <div className="min-h-64">
        {renderSection(step)}
      </div>

      {/* Prev / Next navigation */}
      <div
        className="mt-10 flex items-center justify-between border-t pt-5"
        style={{ borderColor: '#E5E7EB' }}
      >
        <button
          onClick={() => goTo(step - 1)}
          disabled={step === 1}
          className="flex items-center gap-1.5 rounded-lg border px-4 py-2 text-sm font-medium disabled:opacity-40"
          style={{ borderColor: '#E5E7EB', color: '#374151' }}
        >
          ← Previous
        </button>

        {/* Step dots */}
        <div className="flex items-center gap-1.5">
          {EDITOR_STEPS.map((s) => (
            <button
              key={s.id}
              onClick={() => goTo(s.id)}
              className="h-2 rounded-full transition-all"
              style={{
                width:           s.id === step ? '20px' : '8px',
                backgroundColor: s.id === step        ? '#1F4981'
                  : validities[s.id - 1] === 'valid'  ? '#16A34A'
                  : validities[s.id - 1] === 'partial' ? '#F59E0B'
                  : '#D1D5DB',
              }}
              title={s.label}
            />
          ))}
        </div>

        {step < 8 ? (
          <button
            onClick={() => goTo(step + 1)}
            className="flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-medium text-white"
            style={{ backgroundColor: '#1F4981' }}
          >
            Next →
          </button>
        ) : (
          <div className="w-24" />
        )}
      </div>

    </EditorShell>
  );
}

// ── Validity badges ───────────────────────────────────────────────────────

function ValidBadge() {
  return (
    <span
      className="flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium"
      style={{ backgroundColor: '#DCFCE7', color: '#15803D' }}
    >
      <span>✓</span> Complete
    </span>
  );
}

function PartialBadge() {
  return (
    <span
      className="flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium"
      style={{ backgroundColor: '#FEF9C3', color: '#92400E' }}
    >
      <span>!</span> In progress
    </span>
  );
}
