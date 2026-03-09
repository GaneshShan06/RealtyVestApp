"""
api
===
FastAPI application package for DevModel Pro backend.

Exposes:
    POST /api/generate — accepts ProjectConfig JSON, returns .xlsx binary
    POST /api/preview  — accepts ProjectConfig JSON, returns key metrics dict
    GET  /api/health   — liveness check
    CRUD /api/projects — project save/load (Supabase, auth required)
"""
