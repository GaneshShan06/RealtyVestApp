"""
api.routes.projects
====================
CRUD /api/projects — project save/load (Supabase, JWT auth required).

This module is a STUB for Task 01 (Excel engine).
Full implementation is in Task 03 (Auth & Payments).

Endpoints (all require valid Supabase JWT in Authorization header):
    GET    /api/projects          — list the current user's saved projects
    POST   /api/projects          — save a new project config
    GET    /api/projects/{id}     — load a specific project
    PUT    /api/projects/{id}     — update a project config
    DELETE /api/projects/{id}     — delete a project

Each project record contains:
    id         : UUID
    user_id    : UUID (from Supabase Auth)
    name       : str
    config     : ProjectConfig (stored as JSONB in Supabase)
    created_at : datetime
    updated_at : datetime
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/projects", tags=["projects"])

_NOT_IMPLEMENTED = HTTPException(
    status_code=501,
    detail=(
        "Project save/load is not yet available. "
        "It will be enabled in a future release. "
        "For now, download your model directly from /api/generate."
    ),
)


@router.get("")
async def list_projects():
    """List all projects for the authenticated user. (Not yet implemented.)"""
    raise _NOT_IMPLEMENTED


@router.post("")
async def create_project():
    """Save a new project config. (Not yet implemented.)"""
    raise _NOT_IMPLEMENTED


@router.get("/{project_id}")
async def get_project(project_id: str):
    """Load a project by ID. (Not yet implemented.)"""
    raise _NOT_IMPLEMENTED


@router.put("/{project_id}")
async def update_project(project_id: str):
    """Update a project config. (Not yet implemented.)"""
    raise _NOT_IMPLEMENTED


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete a project. (Not yet implemented.)"""
    raise _NOT_IMPLEMENTED
