import asyncio
import os
import sys
import tempfile
from httpx import AsyncClient, ASGITransport

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app.database.connection as db_conn
from app.core.config import settings
from app.database.connection import db_manager
from app.main import app
from app.services.auth_service import auth_service


def _run_in_isolated_env(coro_fn):
    async def runner():
        with tempfile.TemporaryDirectory() as tmpdir:
            orig_dir = db_conn.DATA_DIR
            orig_env = settings.APP_ENV
            orig_allow = settings.ALLOW_JSON_FALLBACK
            orig_uri = settings.MONGODB_URI
            db_conn.DATA_DIR = tmpdir
            db_manager._fallback_collections.clear()
            db_manager.db = None
            db_manager.client = None
            db_manager.is_fallback = False
            settings.APP_ENV = "development"
            settings.ALLOW_JSON_FALLBACK = True
            settings.MONGODB_URI = ""
            try:
                await db_manager.connect()
                await auth_service.init_seed_users()
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                    await coro_fn(ac)
            finally:
                settings.APP_ENV = orig_env
                settings.ALLOW_JSON_FALLBACK = orig_allow
                settings.MONGODB_URI = orig_uri
                db_conn.DATA_DIR = orig_dir
                db_manager._fallback_collections.clear()
                db_manager.db = None
                db_manager.is_fallback = False
    asyncio.run(runner())


def test_health_and_root():
    async def check(ac: AsyncClient):
        r = await ac.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["ml_models"]["sentiment"] == "active"
        assert data["ml_models"]["cyberbullying"] == "active"

    _run_in_isolated_env(check)


def test_user_login():
    async def check(ac: AsyncClient):
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123",
        })
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        assert token is not None

        headers = {"Authorization": f"Bearer {token}"}
        me_res = await ac.get("/api/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "student@university.edu"

    _run_in_isolated_env(check)


def test_ml_sentiment_inference():
    async def check(ac: AsyncClient):
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123",
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        res = await ac.post("/api/ai/sentiment/analyze", json={
            "text": "Great job on completing our machine learning project, feeling proud!",
            "consent_to_store": True,
        }, headers=headers)
        assert res.status_code == 200
        result = res.json()
        assert "sentiment" in result
        assert "confidence" in result
        assert result["confidence"] > 0.0

    _run_in_isolated_env(check)


def test_ml_cyberbullying_inference():
    async def check(ac: AsyncClient):
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123",
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        res = await ac.post("/api/ai/cyberbullying/analyze", json={
            "text": "You are a complete idiot and loser, stop posting here.",
            "consent_to_store": True,
        }, headers=headers)
        assert res.status_code == 200
        result = res.json()
        assert "category" in result
        assert "riskLevel" in result
        assert "safeResponse" in result

    _run_in_isolated_env(check)


def test_screen_time_and_wellbeing():
    async def check(ac: AsyncClient):
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123",
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        post_usage = await ac.post("/api/usage", json={
            "date": "2026-11-20",
            "platform": "YouTube",
            "durationMinutes": 90,
            "sessions": 3,
            "purpose": "Academic Study",
            "notes": "Watched algorithm analysis lectures",
        }, headers=headers)
        assert post_usage.status_code == 200

        score_res = await ac.get("/api/wellbeing/score", headers=headers)
        assert score_res.status_code == 200
        score_data = score_res.json()
        assert 0 <= score_data["overallScore"] <= 100
        assert "category" in score_data

    _run_in_isolated_env(check)


def test_admin_dashboard():
    async def check(ac: AsyncClient):
        legacy_login = await ac.post("/api/auth/login", json={
            "email": "admin@university.edu",
            "password": "Admin@123",
        })
        assert legacy_login.status_code in (401, 403)

        admin_cfg = settings.get_effective_admin_config()
        if not admin_cfg:
            return
        adm_email, adm_pwd, _ = admin_cfg
        login_res = await ac.post("/api/auth/login", json={
            "email": adm_email,
            "password": adm_pwd,
        })
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        admin_res = await ac.get("/api/admin/dashboard", headers=headers)
        assert admin_res.status_code == 200
        admin_data = admin_res.json()
        assert "totalUsers" in admin_data
        assert "cyberbullyingF1Score" in admin_data

    _run_in_isolated_env(check)
