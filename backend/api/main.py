"""
api.main
=========
FastAPI application entry point.

Start the server:
    python -m uvicorn api.main:app --reload --port 8000
    (or: python -m uvicorn api.main:app --host 0.0.0.0 --port 8000)

Endpoints:
    POST /api/generate   — accepts ProjectConfig JSON, returns .xlsx binary
    POST /api/preview    — accepts ProjectConfig JSON, returns metrics JSON (< 2s)
    GET  /api/health     — liveness probe; returns {"status": "ok"}
    CRUD /api/projects   — project save/load (stub; full impl in Task 03)

CORS:
    Development default: http://localhost:3000, http://localhost:5173 (Vite)
    Production: set CORS_ORIGINS env var as comma-separated list of origins

Environment variables:
    CORS_ORIGINS          — comma-separated allowed origins (optional)
    SUPABASE_URL          — Supabase project URL          (Task 03)
    SUPABASE_KEY          — Supabase service-role key      (Task 03)
    STRIPE_SECRET_KEY     — Stripe API secret key          (Task 03)
    STRIPE_WEBHOOK_SECRET — Stripe webhook signing secret  (Task 03)
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()  # load backend/.env (SUPABASE_URL, SUPABASE_SERVICE_KEY, etc.)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import generate, health, preview, projects, stripe_routes


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: warm up the engine so first request isn't slow
    try:
        from api.schemas.project import ProjectConfig
        from excel_engine.builder import preview_model
        preview_model(ProjectConfig())
        print("DevModel Pro API — engine warm-up complete")
    except Exception as exc:
        print(f"Warning: engine warm-up failed: {exc}")
    yield
    # Shutdown (nothing to clean up for now)


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="DevModel Pro API",
    description=(
        "Generate professionally formatted Excel financial models for "
        "US multifamily development projects."
    ),
    version="1.0.0",
    lifespan=lifespan,
    # Don't expose docs in production (set DOCS_ENABLED=true to enable)
    docs_url="/docs" if os.getenv("DOCS_ENABLED", "true").lower() == "true" else None,
    redoc_url="/redoc" if os.getenv("DOCS_ENABLED", "true").lower() == "true" else None,
)


# ── CORS ──────────────────────────────────────────────────────────────────────

_DEFAULT_ORIGINS = "http://localhost:3000,http://localhost:5173"
_raw_origins = os.getenv("CORS_ORIGINS", _DEFAULT_ORIGINS)
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# ── Global error handler — never expose stack traces to clients ───────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catch-all for unhandled exceptions.
    Returns a human-readable message; never exposes the Python traceback.
    """
    return JSONResponse(
        status_code=500,
        content={
            "error": "An unexpected error occurred.",
            "detail": str(exc),
            "suggestion": "Check your inputs and try again, or reset to defaults.",
        },
    )


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(health.router,          prefix="/api")
app.include_router(generate.router,        prefix="/api")
app.include_router(preview.router,         prefix="/api")
app.include_router(projects.router,        prefix="/api")
app.include_router(stripe_routes.router,   prefix="/api")
