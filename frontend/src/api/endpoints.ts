/**
 * Typed wrappers around the FastAPI endpoints.
 */

import type { ProjectConfig, PreviewMetrics } from '../types/project';
import client from './client';

// ── Preview / Generate ────────────────────────────────────────────────────

/** POST /api/preview — returns key metrics in < 2s, no Excel generated */
export async function previewModel(config: ProjectConfig): Promise<PreviewMetrics> {
  const { data } = await client.post<PreviewMetrics>('/preview', config);
  return data;
}

/** POST /api/generate — returns xlsx binary, triggers browser download */
export async function generateModel(config: ProjectConfig): Promise<void> {
  const response = await client.post('/generate', config, {
    responseType: 'blob',
    timeout: 60_000,
  });

  const disposition = response.headers['content-disposition'] as string | undefined;
  let filename = `${config.project_name}_${config.user_role}_model.xlsx`
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '_');

  if (disposition) {
    const match = disposition.match(/filename="?([^";\n]+)"?/);
    if (match) filename = match[1];
  }

  const url = URL.createObjectURL(new Blob([response.data]));
  const a   = document.createElement('a');
  a.href     = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

/** GET /api/health — liveness check */
export async function healthCheck(): Promise<{ status: string }> {
  const { data } = await client.get<{ status: string }>('/health');
  return data;
}

// ── Project CRUD ──────────────────────────────────────────────────────────

/** Shape returned by all /api/projects endpoints */
export interface ProjectRecord {
  id:          string;
  name:        string;
  asset_type:  string;
  city:        string;
  state:       string;
  total_units: number;
  phase_count: number;
  created_at:  string;
  updated_at:  string;
  config:      ProjectConfig;
}

/** GET /api/projects — list current user's projects */
export async function listProjects(): Promise<ProjectRecord[]> {
  const { data } = await client.get<ProjectRecord[]>('/projects');
  return data;
}

/** POST /api/projects — create a new project */
export async function createProject(config: ProjectConfig): Promise<ProjectRecord> {
  const { data } = await client.post<ProjectRecord>('/projects', config);
  return data;
}

/** GET /api/projects/:id — load one project */
export async function getProject(id: string): Promise<ProjectRecord> {
  const { data } = await client.get<ProjectRecord>(`/projects/${id}`);
  return data;
}

/** PUT /api/projects/:id — save updated config */
export async function updateProject(id: string, config: ProjectConfig): Promise<ProjectRecord> {
  const { data } = await client.put<ProjectRecord>(`/projects/${id}`, config);
  return data;
}

/** POST /api/projects/:id/duplicate — copy a project */
export async function duplicateProject(id: string): Promise<ProjectRecord> {
  const { data } = await client.post<ProjectRecord>(`/projects/${id}/duplicate`);
  return data;
}

/** DELETE /api/projects/:id */
export async function deleteProject(id: string): Promise<void> {
  await client.delete(`/projects/${id}`);
}

// ── Stripe ────────────────────────────────────────────────────────────────

export interface CheckoutRequest {
  billing:     'monthly' | 'annual';
  success_url: string;
  cancel_url:  string;
}

/** POST /api/stripe/create-checkout-session — returns Stripe Checkout URL */
export async function createCheckoutSession(body: CheckoutRequest): Promise<{ checkout_url: string }> {
  const { data } = await client.post<{ checkout_url: string }>('/stripe/create-checkout-session', body);
  return data;
}
