from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.core.config import settings
from backend.app.database.connection import db_manager
from backend.app.services.auth_service import auth_service
from backend.app.services.assistant_service import assistant_service

# Routers
from backend.app.api.auth import router as auth_router
from backend.app.api.usage import router as usage_router
from backend.app.api.ai import router as ai_router
from backend.app.api.wellbeing import router as wellbeing_router
from backend.app.api.recommendations import router as recommendations_router
from backend.app.api.analytics import router as analytics_router
from backend.app.api.assistant import router as assistant_router
from backend.app.api.admin import router as admin_router
from backend.app.api.notifications import router as notifications_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Resilify Backend Services...")
    settings.validate_runtime_security()
    await db_manager.connect()
    await auth_service.init_seed_users()
    await db_manager.ensure_single_admin_index()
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
