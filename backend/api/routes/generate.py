"""
api.routes.generate
====================
POST /api/generate

Accepts a ProjectConfig JSON body, runs the full Excel engine, and returns
the .xlsx binary as a file download.

Request body:  ProjectConfig JSON  (missing fields filled with defaults — an
               empty body {} produces the Austin Condo Template).

Response:      application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
               Content-Disposition: attachment; filename="<project>_<role>_model.xlsx"

Error responses:
    422  — Pydantic validation failure (invalid field values)
    500  — Internal engine failure (always returns human-readable detail, never a stack trace)
"""

from __future__ import annotations

import io
import re

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from api.schemas.project import ProjectConfig

router = APIRouter(tags=["model"])


def _safe_filename(project_name: str, role: str) -> str:
    """Build a filesystem-safe .xlsx filename from project name and role."""
    slug = re.sub(r"[^\w\s-]", "", project_name).strip()
    slug = re.sub(r"[\s]+", "_", slug)[:40]
    return f"{slug}_{role}_model.xlsx"


@router.post("/generate")
async def generate_model(config: ProjectConfig) -> StreamingResponse:
    """
    Generate a fully formatted Excel financial model for the given project config.

    The role field (config.user_role) controls which tabs are included:
      developer   — all tabs (Cover, Dashboard, Config, Phase, Consolidated,
                              Waterfall, Sensitivity, Outputs)
      lender      — Cover, Config, Consolidated, Sensitivity
      mezz        — Cover, Config, Consolidated, Waterfall, Sensitivity
      lp          — Cover, Waterfall, Sensitivity
      underwriter — Cover, Config
    """
    from excel_engine.builder import build_model

    try:
        stream = build_model(config)
    except Exception as exc:
        # Never expose internal tracebacks to clients
        raise HTTPException(
            status_code=500,
            detail=f"Model generation failed: {exc}",
        )

    filename = _safe_filename(config.project_name, config.user_role)

    return StreamingResponse(
        io.BytesIO(stream.read()),
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Model-Role":        config.user_role,
            "X-Model-Phases":      str(len(config.phases)),
        },
    )
