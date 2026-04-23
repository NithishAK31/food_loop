"""
FastAPI application entry point.

This module configures the FastAPI app, creates database tables on startup,
sets up CORS middleware for cross-origin requests from the frontend, and
includes all routers. When you run ``uvicorn foodloop.backend.app.main:app``
from the project root, FastAPI will auto-discover this app instance.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .database import engine
from .routers import auth, donors, ngos, volunteers
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# Create database tables on application startup. In a production system,
# migrations (e.g. Alembic) are preferred.
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FoodLoop API", version="1.0.0")

# Allow cross-origin requests from the frontend (typically served over
# file:// in development or from a different port). The wildcard '*' is
# acceptable in a prototype but should be restricted in production.
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers. Each router handles a separate domain of functionality.
app.include_router(auth.router)
app.include_router(donors.router)
app.include_router(ngos.router)
app.include_router(volunteers.router)

# Serve the frontend as static files.  When running the application from
# the project root (e.g. via ``uvicorn backend.app.main:app``), the
# ``frontend`` directory is located two levels up from this file.  We
# compute the absolute path so FastAPI can locate the HTML and assets.
frontend_path = Path(__file__).resolve().parents[2] / "frontend"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")