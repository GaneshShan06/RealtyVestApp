/**
 * Dashboard — project list page (/dashboard)
 *
 * New Project flow:
 *   1. Immediately saves a copy of DEFAULT_PROJECT_CONFIG to savedProjectsStore → gets a real UUID
 *   2. Loads that config into projectStore
 *   3. Navigates to /editor/{uuid}/section/1
 *
 * Before Supabase (Task 03) all persistence is localStorage via savedProjectsStore.
 * The store interface is intentionally Supabase-ready — swap the persist layer in Task 03.
 */
import { useState }                 from 'react';
import { useNavigate }              from 'react-router-dom';
import { useSavedProjectsStore }    from '../store/savedProjectsStore';
import type { SavedProject }        from '../store/savedProjectsStore';
import { useProjectStore }          from '../store/projectStore';
import { DEFAULT_PROJECT_CONFIG }   from '../types/defaults';
import { Badge }                    from '../components/ui/Badge';

// ── Constants ─────────────────────────────────────────────────────────────

const ASSET_BADGE: Record<string, { label: string; variant: 'navy' | 'info' | 'success' | 'warning' }> = {
  condo:     { label: 'Condo',     variant: 'navy'    },
  btr:       { label: 'BTR',       variant: 'success' },
  mixed_use: { label: 'Mixed-Use', variant: 'info'    },
  townhome:  { label: 'Townhome',  variant: 'warning' },
};

// ── Helpers ───────────────────────────────────────────────────────────────

function fmtRelative(iso: string): string {
  const ms   = Date.now() - new Date(iso).getTime();
  const min  = Math.floor(ms / 60_000);
  const hr   = Math.floor(ms / 3_600_000);
  const days = Math.floor(ms / 86_400_000);
  if (min  < 1)  return 'Just now';
  if (min  < 60) return `${min}m ago`;
  if (hr   < 24) return `${hr}h ago`;
  if (days < 30) return `${days}d ago`;
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

// ── Empty-state illustration ──────────────────────────────────────────────
// Inline SVG — a simple building/columns icon in navy tones. No external assets needed.

function EmptyIllustration() {
  return (
    <svg width="96" height="96" viewBox="0 0 96 96" fill="none" aria-hidden>
      {/* Ground line */}
      <rect x="8" y="82" width="80" height="4" rx="2" fill="#E5E7EB" />
      {/* Left tower */}
      <rect x="12" y="38" width="22" height="44" rx="3" fill="#C7D7EF" />
      <rect x="17" y="44" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="26" y="44" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="17" y="56" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="26" y="56" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="17" y="68" width="14" height="14" rx="1" fill="#1F4981" opacity="0.3" />
      {/* Centre tower (tallest) */}
      <rect x="37" y="20" width="22" height="62" rx="3" fill="#1F4981" />
      <rect x="42" y="26" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="51" y="26" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="42" y="38" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="51" y="38" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="42" y="50" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="51" y="50" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="42" y="62" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="51" y="62" width="5" height="7" rx="1" fill="white" opacity="0.3" />
      <rect x="42" y="74" width="12" height="8" rx="1" fill="#C5A572" opacity="0.6" />
      {/* Right tower */}
      <rect x="62" y="44" width="22" height="38" rx="3" fill="#C7D7EF" />
      <rect x="67" y="50" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="76" y="50" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="67" y="62" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="76" y="62" width="5" height="7" rx="1" fill="#1F4981" opacity="0.5" />
      <rect x="67" y="74" width="14" height="8" rx="1" fill="#1F4981" opacity="0.3" />
      {/* Gold "+" new building hint */}
      <circle cx="78" cy="20" r="10" fill="#C5A572" />
      <rect x="77" y="13" width="2" height="14" rx="1" fill="white" />
      <rect x="71" y="19" width="14" height="2" rx="1" fill="white" />
    </svg>
  );
}

// ── Component ─────────────────────────────────────────────────────────────

export default function Dashboard() {
  const navigate    = useNavigate();
  const { projects, saveProject, duplicateProject, deleteProject } = useSavedProjectsStore();
  const { setConfig }  = useProjectStore();

  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [flashId,       setFlashId]       = useState<string | null>(null);
  const [searchQuery,   setSearchQuery]   = useState('');

  // ── New Project ─────────────────────────────────────────────────────────
  // Immediately persists the default config so the editor has a real UUID.

  function handleNewProject() {
    const cfg   = structuredClone(DEFAULT_PROJECT_CONFIG);
    const newId = saveProject('new', cfg);
    setConfig(cfg);
    navigate(`/editor/${newId}/section/1`);
  }

  // ── Open ────────────────────────────────────────────────────────────────

  function handleOpen(project: SavedProject) {
    setConfig(project.config);
    navigate(`/editor/${project.id}/section/1`);
  }

  // ── Duplicate ───────────────────────────────────────────────────────────
  // Stay on dashboard; briefly flash the new card so the user sees it.

  function handleDuplicate(id: string) {
    const newId = duplicateProject(id);
    if (newId) {
      setFlashId(newId);
      setTimeout(() => setFlashId(null), 1800);
    }
  }

  // ── Delete ──────────────────────────────────────────────────────────────

  function handleDeleteConfirm(id: string) {
    deleteProject(id);
    setDeleteConfirm(null);
  }

  // ── Filter ──────────────────────────────────────────────────────────────

  const filtered = projects.filter((p) =>
    [p.name, p.city, p.state].some((s) =>
      s.toLowerCase().includes(searchQuery.toLowerCase()),
    ),
  );

  // ── Render ──────────────────────────────────────────────────────────────

  return (
    <div className="min-h-screen" style={{ backgroundColor: '#F8F9FA' }}>

      {/* ── Top nav ─────────────────────────────────────────────── */}
      <nav
        className="sticky top-0 z-10 flex items-center justify-between border-b px-6 py-3"
        style={{ backgroundColor: '#FFFFFF', borderColor: '#E5E7EB' }}
      >
        <div className="flex items-center gap-2.5">
          <div
            className="flex h-8 w-8 items-center justify-center rounded-md text-sm font-bold text-white"
            style={{ backgroundColor: '#1F4981' }}
          >
            D
          </div>
          <span className="text-base font-semibold" style={{ color: '#1F4981' }}>
            DevModel Pro
          </span>
        </div>

        <div className="flex items-center gap-3">
          <a href="/" className="text-sm hover:underline" style={{ color: '#6B7280' }}>
            Home
          </a>
          <a href="/login" className="text-sm hover:underline" style={{ color: '#6B7280' }}>
            Sign In
          </a>
          <NewProjectButton onClick={handleNewProject} />
        </div>
      </nav>

      {/* ── Main ────────────────────────────────────────────────── */}
      <main className="mx-auto max-w-6xl px-6 py-8">

        {/* Page header */}
        <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1
              className="text-2xl font-bold tracking-tight"
              style={{ color: '#1A1A2E', fontFamily: 'Georgia, "Times New Roman", serif' }}
            >
              Your Projects
            </h1>
            <p className="mt-0.5 text-sm" style={{ color: '#9CA3AF' }}>
              {projects.length === 0
                ? 'No projects yet — create one to get started'
                : `${projects.length} project${projects.length !== 1 ? 's' : ''} saved locally`}
            </p>
          </div>

          <div className="flex items-center gap-3">
            {projects.length > 0 && (
              <input
                type="search"
                placeholder="Search projects…"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="h-9 rounded-lg border px-3 text-sm focus:outline-none focus:ring-2"
                style={{ borderColor: '#E5E7EB', color: '#1A1A2E', width: '200px' }}
              />
            )}
            <NewProjectButton onClick={handleNewProject} />
          </div>
        </div>

        {/* ── Empty state ──────────────────────────────────────── */}
        {projects.length === 0 && (
          <div
            className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed py-20"
            style={{ borderColor: '#E5E7EB' }}
          >
            <EmptyIllustration />
            <h2
              className="mt-5 mb-1.5 text-lg font-semibold"
              style={{ color: '#1A1A2E' }}
            >
              No projects yet
            </h2>
            <p className="mb-7 max-w-sm text-center text-sm" style={{ color: '#9CA3AF' }}>
              Create your first multifamily development model. Configure any US deal
              and download a professional Excel file in under 60 seconds.
            </p>
            <button
              onClick={handleNewProject}
              className="rounded-lg px-6 py-2.5 text-sm font-semibold"
              style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
            >
              Create Your First Project →
            </button>
          </div>
        )}

        {/* ── No search results ────────────────────────────────── */}
        {projects.length > 0 && filtered.length === 0 && (
          <div
            className="rounded-xl border py-12 text-center"
            style={{ borderColor: '#E5E7EB', backgroundColor: '#FFFFFF' }}
          >
            <p className="text-sm" style={{ color: '#9CA3AF' }}>
              No projects match "{searchQuery}"
            </p>
            <button
              onClick={() => setSearchQuery('')}
              className="mt-2 text-sm underline"
              style={{ color: '#1F4981' }}
            >
              Clear search
            </button>
          </div>
        )}

        {/* ── Project grid ─────────────────────────────────────── */}
        {filtered.length > 0 && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                flash={flashId === project.id}
                onOpen={() => handleOpen(project)}
                onDuplicate={() => handleDuplicate(project.id)}
                onDelete={() => setDeleteConfirm(project.id)}
              />
            ))}

            {/* Ghost "New Project" card */}
            <button
              onClick={handleNewProject}
              className="group flex min-h-[172px] flex-col items-center justify-center gap-2.5 rounded-2xl border-2 border-dashed transition-colors"
              style={{ borderColor: '#E5E7EB' }}
              onMouseEnter={(e) => (e.currentTarget.style.borderColor = '#C5A572')}
              onMouseLeave={(e) => (e.currentTarget.style.borderColor = '#E5E7EB')}
            >
              <div
                className="flex h-11 w-11 items-center justify-center rounded-full text-lg font-bold transition-colors"
                style={{ backgroundColor: '#EEF2F9', color: '#1F4981' }}
              >
                +
              </div>
              <span className="text-sm font-medium" style={{ color: '#1F4981' }}>
                New Project
              </span>
            </button>
          </div>
        )}
      </main>

      {/* ── Delete confirmation modal ────────────────────────────── */}
      {deleteConfirm && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ backgroundColor: 'rgba(0,0,0,0.45)' }}
          onClick={() => setDeleteConfirm(null)}
        >
          <div
            className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="mb-1 text-base font-semibold" style={{ color: '#1A1A2E' }}>
              Delete project?
            </h3>
            <p className="mb-5 text-sm" style={{ color: '#6B7280' }}>
              This action cannot be undone. The project and all its configuration
              will be permanently removed.
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setDeleteConfirm(null)}
                className="flex-1 rounded-lg border py-2 text-sm font-medium"
                style={{ borderColor: '#E5E7EB', color: '#374151' }}
              >
                Cancel
              </button>
              <button
                onClick={() => handleDeleteConfirm(deleteConfirm)}
                className="flex-1 rounded-lg py-2 text-sm font-semibold text-white"
                style={{ backgroundColor: '#DC2626' }}
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ── Gold "New Project" button ─────────────────────────────────────────────

function NewProjectButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-semibold transition-opacity hover:opacity-90"
      style={{ backgroundColor: '#C5A572', color: '#1A1A2E' }}
    >
      + New Project
    </button>
  );
}

// ── ProjectCard ───────────────────────────────────────────────────────────

function ProjectCard({
  project, flash, onOpen, onDuplicate, onDelete,
}: {
  project:     SavedProject;
  flash:       boolean;
  onOpen:      () => void;
  onDuplicate: () => void;
  onDelete:    () => void;
}) {
  const badge = ASSET_BADGE[project.asset_type]
    ?? { label: project.asset_type.replace('_', '-'), variant: 'navy' as const };

  return (
    <div
      className="flex flex-col gap-0 rounded-2xl border bg-white transition-shadow hover:shadow-md"
      style={{
        borderColor: flash ? '#C5A572' : '#E5E7EB',
        boxShadow:   flash ? '0 0 0 2px #C5A572' : undefined,
        transition:  'box-shadow 0.3s ease, border-color 0.3s ease',
      }}
    >
      {/* ── Card body ───────────────────────────────────────────── */}
      <div className="flex flex-1 flex-col gap-3 p-5">

        {/* Title + location */}
        <div>
          <h3
            className="truncate text-sm font-semibold leading-snug"
            style={{ color: '#1A1A2E' }}
            title={project.name}
          >
            {project.name}
          </h3>
          {(project.city || project.state) && (
            <p className="mt-0.5 text-xs" style={{ color: '#9CA3AF' }}>
              {[project.city, project.state].filter(Boolean).join(', ')}
            </p>
          )}
        </div>

        {/* Badge row: asset type · units · phases */}
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={badge.variant}>{badge.label}</Badge>
          <span className="text-xs" style={{ color: '#9CA3AF' }}>
            {project.total_units} units
          </span>
          <span className="text-xs" style={{ color: '#9CA3AF' }}>
            ·
          </span>
          <span className="text-xs" style={{ color: '#9CA3AF' }}>
            {project.phase_count} {project.phase_count === 1 ? 'phase' : 'phases'}
          </span>
        </div>

        {/* Last modified */}
        <p className="text-xs" style={{ color: '#9CA3AF' }}>
          Modified {fmtRelative(project.last_modified)}
        </p>
      </div>

      {/* ── Card actions (always visible) ───────────────────────── */}
      <div
        className="flex items-center gap-0 border-t"
        style={{ borderColor: '#F3F4F6' }}
      >
        <button
          onClick={onOpen}
          className="flex flex-1 items-center justify-center gap-1.5 py-2.5 text-xs font-semibold transition-colors hover:bg-gray-50"
          style={{ color: '#1F4981' }}
        >
          Open →
        </button>

        <div className="w-px self-stretch" style={{ backgroundColor: '#F3F4F6' }} />

        <button
          onClick={onDuplicate}
          className="flex flex-1 items-center justify-center gap-1.5 py-2.5 text-xs font-medium transition-colors hover:bg-gray-50"
          style={{ color: '#6B7280' }}
          title="Duplicate project"
        >
          ⎘ Copy
        </button>

        <div className="w-px self-stretch" style={{ backgroundColor: '#F3F4F6' }} />

        <button
          onClick={onDelete}
          className="flex flex-1 items-center justify-center gap-1.5 py-2.5 text-xs font-medium transition-colors hover:bg-red-50"
          style={{ color: '#9CA3AF' }}
          title="Delete project"
        >
          ✕ Delete
        </button>
      </div>
    </div>
  );
}
