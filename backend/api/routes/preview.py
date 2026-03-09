"""
api.routes.preview
===================
POST /api/preview

Accepts a ProjectConfig JSON body, runs layers 0–4 only (no Excel file
generated), and returns key return metrics as JSON in < 2 seconds.

This endpoint drives the live IRR preview panel in the web UI. It is called
on every form change that affects a metric (debounced on the frontend).

Request body:  ProjectConfig JSON  (defaults fill any missing fields)

Response:
    {
        "unlevered_irr":        float,   # annual, e.g. 0.2861
        "levered_irr":          float,   # annual (aggregate LFCF across phases)
        "lp_irr":               float,
        "gp_irr":               float,
        "lp_em":                float,   # equity multiple, e.g. 3.24
        "gp_em":                float,
        "net_profit":           float,   # $
        "profit_margin":        float,   # 0.478 = 47.8%
        "total_units":          int,
        "total_gfa":            float,   # SF
        "total_costs":          float,   # $
        "total_gross_revenue":  float,   # $
        "peak_debt":            float,   # $
        "total_equity_required": float,  # $
        "n_months":             int,
    }

Error responses:
    422  — Validation failure
    500  — Calculation failure
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.schemas.project import ProjectConfig

router = APIRouter(tags=["model"])


@router.post("/preview")
async def preview_model_endpoint(config: ProjectConfig) -> dict:
    """
    Run model layers 0–4 and return key metrics (no Excel generated).
    Designed to complete in < 2 seconds for live UI updates.
    """
    from excel_engine.builder import preview_model

    try:
        metrics = preview_model(config)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Preview calculation failed: {exc}",
        )

    return metrics
