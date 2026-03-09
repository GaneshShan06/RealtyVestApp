/**
 * Typed wrappers around the FastAPI endpoints.
 */

import type { ProjectConfig, PreviewMetrics } from '../types/project';
import client from './client';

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

  // Build a safe filename from Content-Disposition header or fall back to project name
  const disposition = response.headers['content-disposition'] as string | undefined;
  let filename = `${config.project_name}_${config.user_role}_model.xlsx`
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '_');

  if (disposition) {
    const match = disposition.match(/filename="?([^";\n]+)"?/);
    if (match) filename = match[1];
  }

  // Trigger browser file download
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
