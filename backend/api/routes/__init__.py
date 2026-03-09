"""
api.routes
===========
FastAPI route modules, registered onto the main app in api/main.py.

Route modules:
    health    — GET  /api/health
    generate  — POST /api/generate   (Excel file download)
    preview   — POST /api/preview    (fast metrics JSON)
    projects      — CRUD /api/projects   (Supabase persistence, Task 03)
    stripe_routes — Stripe checkout + webhook (Task 03)
"""

from api.routes import generate, health, preview, projects, stripe_routes

__all__ = ["generate", "health", "preview", "projects", "stripe_routes"]
