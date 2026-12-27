from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings, UPLOAD_DIR, REPORTS_DIR
from app.db.database import create_tables
from app.api.routes import auth, detection, analyses, admin, models

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered deepfake and misinformation detection API. "
        "Supports image, video, text, audio deepfake detection, and fact verification."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(auth.router, prefix="/api")
app.include_router(detection.router, prefix="/api")
app.include_router(analyses.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(models.router, prefix="/api")


@app.on_event("startup")
async def startup():
    import os
    # Skip table creation during testing — conftest sets up its own SQLite DB
    if os.environ.get("TESTING") != "1":
        create_tables()


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "organization": settings.ORGANIZATION,
    }
