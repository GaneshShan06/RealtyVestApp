/**
 * useProjects — API-backed project list with CRUD operations.
 *
 * Fetches from GET /api/projects on mount.
 * Each mutating operation updates the local list optimistically.
 * Used by Dashboard. EditorForm calls the API functions directly.
 */
import { useState, useEffect, useCallback } from 'react';
import { toFriendlyError } from '../utils/errorUtils';
import type { ProjectRecord } from '../api/endpoints';
import {
  listProjects as listProjectsApi,
  createProject as createProjectApi,
  updateProject as updateProjectApi,
  duplicateProject as duplicateProjectApi,
  deleteProject as deleteProjectApi,
} from '../api/endpoints';
import type { ProjectConfig } from '../types/project';

export function useProjects() {
  const [projects,  setProjects]  = useState<ProjectRecord[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error,     setError]     = useState<string | null>(null);

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await listProjectsApi();
      setProjects(data);
    } catch (err) {
      setError(toFriendlyError(err));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function createProject(config: ProjectConfig): Promise<ProjectRecord> {
    const project = await createProjectApi(config);
    setProjects((prev) => [project, ...prev]);
    return project;
  }

  async function updateProject(id: string, config: ProjectConfig): Promise<ProjectRecord> {
    const project = await updateProjectApi(id, config);
    setProjects((prev) => prev.map((p) => (p.id === id ? project : p)));
    return project;
  }

  async function duplicateProject(id: string): Promise<ProjectRecord> {
    const project = await duplicateProjectApi(id);
    setProjects((prev) => [project, ...prev]);
    return project;
  }

  async function deleteProject(id: string): Promise<void> {
    await deleteProjectApi(id);
    setProjects((prev) => prev.filter((p) => p.id !== id));
  }

  return {
    projects,
    isLoading,
    error,
    reload: load,
    createProject,
    updateProject,
    duplicateProject,
    deleteProject,
  };
}
