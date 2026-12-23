import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure backend directory is on sys.path both locally and in Vercel Serverless (Root Directory: backend)
_BACKEND_ROOT = str(Path(__file__).resolve().parents[1])
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.core.config import settings
from app.database.connection import db_manager
from app.services.auth_service import auth_service
from app.services.assistant_service import assistant_service

# Routers
from app.api.auth import router as auth_router
from app.api.usage import router as usage_router
from app.api.ai import router as ai_router
from app.api.wellbeing import router as wellbeing_router
from app.api.recommendations import router as recommendations_router
from app.api.analytics import router as analytics_router
from app.api.assistant import router as assistant_router
from app.api.admin import router as admin_router
from app.api.notifications import router as notifications_router

_startup_initialized = False


async def ensure_runtime_ready() -> None:
    global _startup_initialized
    if not _startup_initialized or (db_manager.db is None and not db_manager.is_fallback):
        settings.validate_runtime_security()
        await db_manager.connect()
        await auth_service.init_seed_users()
        await db_manager.ensure_single_admin_index()
        _startup_initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Resilify Backend Services...")
    await ensure_runtime_ready()
    yield
    print("Shutting down Resilify Backend Services...")
    await db_manager.disconnect()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="AI-Powered Digital Wellbeing and Social Media Resilience Assistant for everyday users, professionals, and students.",
    lifespan=lifespan,
)

# CORS configuration
allow_creds = "*" not in settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def serverless_startup_guard(request: Request, call_next):
    # Guarantees DB initialization in serverless environments that do not execute ASGI lifespan
    if db_manager.db is None and not db_manager.is_fallback:
        await ensure_runtime_ready()
    return await call_next(request)

# Register API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(usage_router, prefix=settings.API_V1_STR)
app.include_router(ai_router, prefix=settings.API_V1_STR)
app.include_router(wellbeing_router, prefix=settings.API_V1_STR)
app.include_router(recommendations_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)
app.include_router(assistant_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(notifications_router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    return {
        "project": settings.PROJECT_NAME,
        "academic_degree": "B.Tech Information Technology",
        "status": "online",
        "docs_url": "/docs",
    }


@app.get("/api/health")
async def health_check():
    if db_manager.db_status == "mongodb" and not db_manager.is_fallback and db_manager.db is not None:
        return {
            "status": "healthy",
            "database": "mongodb",
            "environment": settings.APP_ENV,
            "databaseConnected": True,
            "fallbackMode": False,
            "geminiConfigured": assistant_service.is_gemini_configured(),
            "ml_models": {
                "sentiment": "active",
                "cyberbullying": "active",
            },
        }

    if db_manager.is_fallback and settings.ALLOW_JSON_FALLBACK and settings.APP_ENV != "production":
        return {
            "status": "healthy",
            "database": "fallback_store",
            "environment": settings.APP_ENV,
            "databaseConnected": False,
            "fallbackMode": True,
            "geminiConfigured": assistant_service.is_gemini_configured(),
            "ml_models": {
                "sentiment": "active",
                "cyberbullying": "active",
            },
        }

    return JSONResponse(
        status_code=503,
        content={
            "status": "unhealthy",
            "database": "unavailable",
            "environment": settings.APP_ENV,
            "databaseConnected": False,
            "fallbackMode": False,
        },
    )
