import asyncio
import pytest
from httpx import AsyncClient, ASGITransport
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from backend.app.main import app

@pytest.mark.asyncio
async def test_health_and_root():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["ml_models"]["sentiment"] == "active"
        assert data["ml_models"]["cyberbullying"] == "active"

@pytest.mark.asyncio
async def test_student_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123"
        })
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        assert token is not None

        # Verify /api/auth/me
        headers = {"Authorization": f"Bearer {token}"}
        me_res = await ac.get("/api/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "student@university.edu"

@pytest.mark.asyncio
async def test_ml_sentiment_inference():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123"
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Analyze positive text
        res = await ac.post("/api/ai/sentiment/analyze", json={
            "text": "Great job on completing our machine learning project, feeling proud!",
            "consent_to_store": True
        }, headers=headers)
        assert res.status_code == 200
        result = res.json()
        assert "sentiment" in result
        assert "confidence" in result
        assert result["confidence"] > 0.0

@pytest.mark.asyncio
async def test_ml_cyberbullying_inference():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123"
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Analyze insulting language
        res = await ac.post("/api/ai/cyberbullying/analyze", json={
            "text": "You are a complete idiot and loser, stop posting here.",
            "consent_to_store": True
        }, headers=headers)
        assert res.status_code == 200
        result = res.json()
        assert "category" in result
        assert "riskLevel" in result
        assert "safeResponse" in result

@pytest.mark.asyncio
async def test_screen_time_and_wellbeing():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={
            "email": "student@university.edu",
            "password": "Student@123"
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Log usage
        post_usage = await ac.post("/api/usage", json={
            "date": "2026-11-20",
            "platform": "YouTube",
            "durationMinutes": 90,
            "sessions": 3,
            "purpose": "Academic Study",
            "notes": "Watched algorithm analysis lectures"
        }, headers=headers)
        assert post_usage.status_code == 200

        # Check wellbeing score
        score_res = await ac.get("/api/wellbeing/score", headers=headers)
        assert score_res.status_code == 200
        score_data = score_res.json()
        assert 0 <= score_data["overallScore"] <= 100
        assert "category" in score_data

@pytest.mark.asyncio
async def test_admin_dashboard():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={
            "email": "admin@university.edu",
            "password": "Admin@123"
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        admin_res = await ac.get("/api/admin/dashboard", headers=headers)
        assert admin_res.status_code == 200
        admin_data = admin_res.json()
        assert "totalStudents" in admin_data
        assert "cyberbullyingF1Score" in admin_data
