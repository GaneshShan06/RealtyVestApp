"""
api.routes.health
==================
GET /api/health — liveness probe used by Railway/Render health checks.
"""

from fastapi import APIRouter

router = APIRouter(tags=["ops"])


@router.get("/health")
async def health() -> dict:
    """Returns 200 OK when the API is running."""
    return {"status": "ok"}
