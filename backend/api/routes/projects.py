"""
api.routes.projects
====================
CRUD /api/projects — project save/load backed by Supabase.

All endpoints require a valid Supabase JWT in the Authorization: Bearer header.
The service-role key is used server-side so RLS is bypassed and user_id is
enforced manually in every query.

Endpoints:
    GET    /api/projects                  — list user's projects (newest first)
    POST   /api/projects                  — create a new project
    GET    /api/projects/{id}             — load one project
    PUT    /api/projects/{id}             — update project config
    DELETE /api/projects/{id}             — delete project
    POST   /api/projects/{id}/duplicate   — copy a project
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from api.middleware.auth import require_user, _get_client
from api.schemas.project import ProjectConfig

router = APIRouter(prefix="/projects", tags=["projects"])


# ── Response model ─────────────────────────────────────────────────────────

class ProjectRecord(BaseModel):
    id:          str
    name:        str
    asset_type:  str
    city:        str
    state:       str
    total_units: int
    phase_count: int
    created_at:  str
    updated_at:  str
    config:      dict


def _to_record(row: dict) -> ProjectRecord:
    cfg        = row["config"]
    unit_mix   = (cfg.get("phases") or [{}])[0].get("unit_mix", [])
    total_units = sum(u.get("count", 0) for u in unit_mix)
    return ProjectRecord(
        id          = row["id"],
        name        = row["name"],
        asset_type  = cfg.get("asset_type", "condo"),
        city        = cfg.get("city", ""),
        state       = cfg.get("state", ""),
        total_units = total_units,
        phase_count = len(cfg.get("phases") or [1]),
        created_at  = row["created_at"],
        updated_at  = row["updated_at"],
        config      = cfg,
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.get("", response_model=list[ProjectRecord])
async def list_projects(user=Depends(require_user)):
    sb     = _get_client()
    result = (
        sb.table("projects")
          .select("*")
          .eq("user_id", user.id)
          .is_("deleted_at", "null")
          .order("updated_at", desc=True)
          .execute()
    )
    return [_to_record(r) for r in result.data]


@router.post("", response_model=ProjectRecord, status_code=201)
async def create_project(config: ProjectConfig, user=Depends(require_user)):
    sb      = _get_client()
    payload = {
        "user_id": user.id,
        "name":    config.project_name or "Untitled Project",
        "config":  config.model_dump(mode="json"),
    }
    result = sb.table("projects").insert(payload).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create project.")
    return _to_record(result.data[0])


@router.get("/{project_id}", response_model=ProjectRecord)
async def get_project(project_id: str, user=Depends(require_user)):
    sb     = _get_client()
    result = (
        sb.table("projects")
          .select("*")
          .eq("id", project_id)
          .eq("user_id", user.id)
          .is_("deleted_at", "null")
          .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Project not found.")
    return _to_record(result.data[0])


@router.put("/{project_id}", response_model=ProjectRecord)
async def update_project(project_id: str, config: ProjectConfig, user=Depends(require_user)):
    sb      = _get_client()
    payload = {
        "name":       config.project_name or "Untitled Project",
        "config":     config.model_dump(mode="json"),
        "updated_at": _now_iso(),
    }
    result = (
        sb.table("projects")
          .update(payload)
          .eq("id", project_id)
          .eq("user_id", user.id)
          .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Project not found.")
    return _to_record(result.data[0])


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, user=Depends(require_user)):
    sb = _get_client()
    sb.table("projects").update({"deleted_at": _now_iso()}).eq("id", project_id).eq("user_id", user.id).execute()


@router.post("/{project_id}/duplicate", response_model=ProjectRecord, status_code=201)
async def duplicate_project(project_id: str, user=Depends(require_user)):
    sb   = _get_client()
    orig = (
        sb.table("projects")
          .select("*")
          .eq("id", project_id)
          .eq("user_id", user.id)
          .is_("deleted_at", "null")
          .execute()
    )
    if not orig.data:
        raise HTTPException(status_code=404, detail="Project not found.")

    row    = orig.data[0]
    cfg    = dict(row["config"])
    cfg["project_name"] = f"{cfg.get('project_name', 'Untitled')} (Copy)"

    payload = {
        "user_id": user.id,
        "name":    f"{row['name']} (Copy)",
        "config":  cfg,
    }
    result = sb.table("projects").insert(payload).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to duplicate project.")
    return _to_record(result.data[0])
