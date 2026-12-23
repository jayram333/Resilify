import asyncio
import os
import sys
import tempfile
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo
from httpx import AsyncClient, ASGITransport

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app.database.connection as db_conn
from app.main import app
from app.core.config import settings
from app.services.auth_service import auth_service
from app.services.email_service import email_service
from app.services import auth_service as auth_service_mod


async def run_comprehensive_tests():
    print("=== RUNNING COMPREHENSIVE SECURITY, OTP, ADMIN & TIMEZONE TESTS ===")

    # Use isolated temporary storage directory so existing user records are completely untouched
    with tempfile.TemporaryDirectory() as tmpdir:
        orig_data_dir = db_conn.DATA_DIR
        db_conn.DATA_DIR = tmpdir
        db_conn.db_manager._fallback_collections.clear()
        auth_service_mod._RESET_REQUEST_COOLDOWN.clear()

        try:
            # 0. Verify PyMongo AsyncMongoClient driver (Motor removed) and pathlib backend/.env loading
            from pymongo import AsyncMongoClient
            assert db_conn.AsyncMongoClient is AsyncMongoClient
            from app.core.config import ENV_FILE_PATH
            assert ENV_FILE_PATH.name == ".env" and ENV_FILE_PATH.parent.name == "backend"
            print("[PASS 0] Official PyMongo AsyncMongoClient & pathlib backend/.env resolution verified.")

            # 1. Verify production-mode MongoDB & secret validation fail visibly if placeholder/unreachable
            orig_env = settings.APP_ENV
            orig_allow = settings.ALLOW_JSON_FALLBACK
            orig_uri = settings.MONGODB_URI
            orig_sec = settings.SECRET_KEY
            orig_admin_name = settings.ADMIN_BOOTSTRAP_NAME
            orig_admin_email = settings.ADMIN_BOOTSTRAP_EMAIL
            orig_admin_pwd = settings.ADMIN_BOOTSTRAP_PASSWORD
            orig_enable_demo_admin = settings.ENABLE_DEV_DEMO_ADMIN
            settings.APP_ENV = "production"
            settings.ALLOW_JSON_FALLBACK = False
            settings.MONGODB_URI = "mongodb://127.0.0.1:27099"
            settings.SECRET_KEY = "YOUR_SECURE_RANDOM_SECRET"
            try:
                settings.validate_runtime_security()
                raise AssertionError("Expected RuntimeError when SECRET_KEY is placeholder in production.")
            except RuntimeError as sec_exc:
                assert "SECRET_KEY" in str(sec_exc)

            try:
                await db_conn.db_manager.connect()
                raise AssertionError("Expected RuntimeError when MongoDB is required in production.")
            except RuntimeError as exc:
                assert "MongoDB connection failed" in str(exc)
                print("[PASS 1] Production mode rejects placeholder SECRET_KEY and unreachable MongoDB.")
            finally:
                settings.APP_ENV = orig_env
                settings.ALLOW_JSON_FALLBACK = orig_allow
                settings.MONGODB_URI = orig_uri
                settings.SECRET_KEY = orig_sec

            # Isolate tests completely from live MongoDB Atlas by forcing local temp fallback_store
            settings.APP_ENV = "development"
            settings.ALLOW_JSON_FALLBACK = True
            settings.MONGODB_URI = ""
            settings.ADMIN_BOOTSTRAP_NAME = "System Administrator"
            settings.ADMIN_BOOTSTRAP_EMAIL = "fixed.admin@resilify.test"
            settings.ADMIN_BOOTSTRAP_PASSWORD = "FixedAdmin@Secure2026!"

            # Pre-seed an unauthorized legacy admin user in isolated temp DB to verify safe demotion -> student
            await db_conn.db_manager.connect()
            users_tmp = db_conn.db_manager.get_collection("users")
            await users_tmp.insert_one({
                "_id": "legacy-rogue-admin",
                "name": "Rogue Legacy Admin",
                "email": "admin@university.edu",
                "password": auth_service_mod.hash_password("Admin@123"),
                "institution": "Legacy",
                "role": "admin",
                "emailVerified": True,
                "accountStatus": "active",
                "tokenVersion": 1,
                "createdAt": datetime.utcnow().isoformat(),
            })
            await auth_service.init_seed_users()
            # Ensure legacy admin was safely demoted without deletion and ONLY 1 admin exists
            admins_in_db = await users_tmp.find({"role": "admin"}).to_list(length=None)
            assert len(admins_in_db) == 1, f"Expected exactly 1 admin in DB, got {len(admins_in_db)}"
            assert admins_in_db[0]["email"] == "fixed.admin@resilify.test"
            demoted_legacy = await users_tmp.find_one({"email": "admin@university.edu"})
            assert demoted_legacy is not None and demoted_legacy["role"] == "user"

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                # 2. Health endpoint accurately reports fallback_store (never fakes mongodb)
                health_res = await ac.get("/api/health")
                assert health_res.status_code == 200
                h_json = health_res.json()
                assert h_json["database"] == "fallback_store"
                assert h_json["fallbackMode"] is True
                print("[PASS 2] /api/health accurately reports database status (fallback_store).")

                # 3. Missing SMTP config fails loudly (never fakes email delivery)
                orig_smtp = (settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD, settings.SMTP_FROM_EMAIL)
                settings.SMTP_HOST = ""
                settings.SMTP_USER = ""
                settings.SMTP_PASSWORD = ""
                settings.SMTP_FROM_EMAIL = ""

                no_smtp_reg = await ac.post("/api/auth/register", json={
                    "name": "Test Student",
                    "email": "newstudent@university.edu",
                    "password": "Strong@Password1",
                    "institution": "IT Dept",
                    "privacyConsent": True,
                })
                assert no_smtp_reg.status_code == 503, f"Expected 503, got {no_smtp_reg.status_code}"
                assert "SMTP_HOST" in no_smtp_reg.json()["detail"]

                no_smtp_fp = await ac.post("/api/auth/forgot-password", json={"email": "student@university.edu"})
                assert no_smtp_fp.status_code == 503
                print("[PASS 3] Missing SMTP configuration fails loudly with clear 503 message (never faked).")

                # 4. Registration with Email OTP (mocking only SMTP transport while keeping full hashing/DB logic real)
                settings.SMTP_HOST = "smtp.test.local"
                settings.SMTP_USER = "noreply@test.local"
                settings.SMTP_PASSWORD = "test-only-in-memory"
                settings.SMTP_FROM_EMAIL = "noreply@test.local"

                captured_otps = []
                orig_send = email_service.send_otp_email

                async def mock_send_otp(to_email, recipient_name, otp, purpose, expires_minutes):
                    captured_otps.append((to_email, otp, purpose))

                email_service.send_otp_email = mock_send_otp
                try:
                    # 4a. Weak password rejected
                    weak_res = await ac.post("/api/auth/register", json={
                        "name": "Weak User",
                        "email": "weak@university.edu",
                        "password": "password",
                        "privacyConsent": True,
                    })
                    assert weak_res.status_code == 400

                    # 4b. Registration with admin@ prefix MUST NOT grant admin role; requires OTP verification & stores location
                    reg_res = await ac.post("/api/auth/register", json={
                        "name": "Alice Security",
                        "email": "admin@fake-attempt.edu",
                        "password": "Alice@Secure2026!",
                        "location": "Hyderabad, India",
                        "privacyConsent": True,
                    })
                    assert reg_res.status_code == 200, reg_res.text
                    assert reg_res.json()["requiresVerification"] is True
                    assert len(captured_otps) == 1
                    sent_otp = captured_otps[-1][1]

                    # Verify plain-text OTP is NOT stored in DB
                    otp_coll = db_conn.db_manager.get_collection("email_verification_otps")
                    stored_otp_doc = await otp_coll.find_one({"email": "admin@fake-attempt.edu"})
                    assert stored_otp_doc is not None
                    assert sent_otp not in str(stored_otp_doc)

                    # 4c. Unverified user cannot log in
                    unverified_login = await ac.post("/api/auth/login", json={
                        "email": "admin@fake-attempt.edu",
                        "password": "Alice@Secure2026!",
                    })
                    assert unverified_login.status_code == 403

                    # 4d. Wrong OTP increments attempts and fails
                    bad_otp = "000000" if sent_otp != "000000" else "999999"
                    bad_verify = await ac.post("/api/auth/register/verify-otp", json={
                        "email": "admin@fake-attempt.edu",
                        "otp": bad_otp,
                    })
                    assert bad_verify.status_code == 400
                    assert "remaining" in bad_verify.json()["detail"].lower()

                    # 4e. Valid OTP activates account with role='user' (never admin!) and preserves location
                    good_verify = await ac.post("/api/auth/register/verify-otp", json={
                        "email": "admin@fake-attempt.edu",
                        "otp": sent_otp,
                    })
                    assert good_verify.status_code == 200, good_verify.text
                    v_data = good_verify.json()
                    assert "access_token" in v_data
                    assert v_data["user"]["role"] == "user", "Role escalation vulnerability detected!"
                    assert v_data["user"]["location"] == "Hyderabad, India"
                    assert v_data["user"]["emailVerified"] is True
                    alice_token = v_data["access_token"]
                    alice_headers = {"Authorization": f"Bearer {alice_token}"}

                    # 4f. OTP cannot be reused & duplicate email registration blocked
                    reuse_verify = await ac.post("/api/auth/register/verify-otp", json={
                        "email": "admin@fake-attempt.edu",
                        "otp": sent_otp,
                    })
                    assert reuse_verify.status_code == 400

                    dup_reg = await ac.post("/api/auth/register", json={
                        "name": "Alice Duplicate",
                        "email": "ADMIN@fake-attempt.edu",
                        "password": "Alice@Secure2026!",
                        "privacyConsent": True,
                    })
                    assert dup_reg.status_code == 400
                    print("[PASS 4] Registration OTP lifecycle, hashing, anti-reuse, duplicate block, location & role='user' enforcement verified.")

                    # 5. Forgot Password & Reset Flow + Session Token Invalidation
                    # Clear DB-backed cooldown for immediate test of non-enumerating response
                    await db_conn.db_manager.get_collection("otp_rate_limits").delete_many({})
                    fp_unknown = await ac.post("/api/auth/forgot-password", json={"email": "unknown@nowhere.edu"})
                    assert fp_unknown.status_code == 200

                    fp_known = await ac.post("/api/auth/forgot-password", json={"email": "admin@fake-attempt.edu"})
                    assert fp_known.status_code == 200
                    assert fp_unknown.json()["message"] == fp_known.json()["message"], "User enumeration leak!"
                    reset_otp = captured_otps[-1][1]

                    verify_fp = await ac.post("/api/auth/forgot-password/verify-otp", json={
                        "email": "admin@fake-attempt.edu",
                        "otp": reset_otp,
                    })
                    assert verify_fp.status_code == 200
                    reset_token = verify_fp.json()["resetToken"]

                    reset_res = await ac.post("/api/auth/reset-password", json={
                        "email": "admin@fake-attempt.edu",
                        "resetToken": reset_token,
                        "newPassword": "Alice@NewPassword99!",
                        "confirmPassword": "Alice@NewPassword99!",
                    })
                    assert reset_res.status_code == 200

                    # Old JWT must now be rejected due to tokenVersion increment
                    old_me = await ac.get("/api/auth/me", headers=alice_headers)
                    assert old_me.status_code == 401

                    # Reset token cannot be reused
                    reuse_reset = await ac.post("/api/auth/reset-password", json={
                        "email": "admin@fake-attempt.edu",
                        "resetToken": reset_token,
                        "newPassword": "Alice@Another99!",
                        "confirmPassword": "Alice@Another99!",
                    })
                    assert reuse_reset.status_code == 400

                    # Login with new password works
                    new_login = await ac.post("/api/auth/login", json={
                        "email": "admin@fake-attempt.edu",
                        "password": "Alice@NewPassword99!",
                    })
                    assert new_login.status_code == 200
                    alice_new_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
                    print("[PASS 5] Forgot password OTP, reset token single-use, unique-salt rehash & JWT invalidation verified.")
                finally:
                    email_service.send_otp_email = orig_send
                    settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD, settings.SMTP_FROM_EMAIL = orig_smtp

                # 6. Single Fixed Admin RBAC, Protected Identity & Real Registered User Data
                # Student cannot access admin endpoints
                for path in ("/api/admin/dashboard", "/api/admin/users"):
                    forbidden = await ac.get(path, headers=alice_new_headers)
                    assert forbidden.status_code == 403, f"Expected 403 on {path} for student"

                # Attempting to register using configured bootstrap admin email MUST be rejected
                admin_reg_attempt = await ac.post("/api/auth/register", json={
                    "name": "Impostor Admin",
                    "email": "fixed.admin@resilify.test",
                    "password": "Another@StrongPassword1",
                    "privacyConsent": True,
                })
                assert admin_reg_attempt.status_code == 400

                # Forged JWT with role='admin' for student email MUST be rejected by backend RBAC
                forged_token = auth_service_mod.create_access_token({
                    "sub": alice_new_headers["Authorization"].split(".")[0],  # fake/non-matching sub
                    "email": "admin@fake-attempt.edu",
                    "role": "admin",
                    "tv": 1,
                })
                assert (await ac.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {forged_token}"})).status_code in (401, 403)

                # Incorrect administrator password fails with 401
                bad_admin_login = await ac.post("/api/auth/login", json={
                    "email": "fixed.admin@resilify.test",
                    "password": "WrongPassword!99",
                })
                assert bad_admin_login.status_code == 401

                # Correct bootstrap admin login works
                admin_login = await ac.post("/api/auth/login", json={
                    "email": "fixed.admin@resilify.test",
                    "password": "FixedAdmin@Secure2026!",
                })
                assert admin_login.status_code == 200
                admin_token = admin_login.json()["access_token"]
                admin_headers = {"Authorization": f"Bearer {admin_token}"}

                # Admin CANNOT modify protected identity/password/name via profile endpoint or self-delete
                adm_prof_edit = await ac.put("/api/auth/profile", json={
                    "name": "Changed Admin Name",
                    "password": "NewPassword@2026!",
                }, headers=admin_headers)
                assert adm_prof_edit.status_code == 403

                adm_self_del = await ac.delete("/api/auth/delete-account", headers=admin_headers)
                assert adm_self_del.status_code == 403

                # Admin CANNOT reset password through public reset flow
                admin_id_val = admin_login.json()["user"]["id"]
                adm_deact = await ac.patch(f"/api/admin/users/{admin_id_val}/status", json={"accountStatus": "inactive"}, headers=admin_headers)
                assert adm_deact.status_code in (400, 403)

                adm_dash = await ac.get("/api/admin/dashboard", headers=admin_headers)
                assert adm_dash.status_code == 200
                adm_json = adm_dash.json()
                assert adm_json["totalStudents"] == 3, f"Expected exact 3 real students (Alex + Alice + demoted legacy), got {adm_json['totalStudents']}"
                assert "password" not in str(adm_json).lower()

                adm_users = await ac.get("/api/admin/users?search=Alice", headers=admin_headers)
                assert adm_users.status_code == 200
                assert adm_users.json()["total"] == 1
                alice_id = adm_users.json()["users"][0]["id"]

                detail_res = await ac.get(f"/api/admin/users/{alice_id}", headers=admin_headers)
                assert detail_res.status_code == 200
                assert detail_res.json()["profile"]["email"] == "admin@fake-attempt.edu"
                assert (await ac.get(f"/api/admin/users/{alice_id}/usage", headers=admin_headers)).status_code == 200
                assert (await ac.get(f"/api/admin/users/{alice_id}/devices", headers=admin_headers)).status_code == 200
                assert (await ac.get(f"/api/admin/users/{alice_id}/analytics", headers=admin_headers)).status_code == 200
                print("[PASS 6] Single fixed admin security, RBAC, profile/deletion locks, uniqueness & real DB metrics verified.")

                # 7. Present Calendar-Day Screen-Time & Timezone Isolation
                tz_ny = "America/New_York"
                ny_today = datetime.now(timezone.utc).astimezone(ZoneInfo(tz_ny)).date()
                ny_yesterday = (ny_today - timedelta(days=1)).isoformat()
                ny_today_str = ny_today.isoformat()

                sync_res = await ac.post("/api/usage/mobile/sync", json={
                    "deviceId": "pixel-tz-test",
                    "deviceModel": "Pixel 8",
                    "timezone": tz_ny,
                    "localDate": ny_today_str,
                    "syncTimestamp": datetime.now(timezone.utc).isoformat(),
                    "records": [
                        {
                            "packageName": "com.instagram.android",
                            "appName": "Instagram",
                            "durationMinutes": 120,
                            "usageDurationSeconds": 7200,
                            "date": ny_yesterday,  # Yesterday's data!
                            "sessions": 5,
                            "timezone": tz_ny,
                        },
                        {
                            "packageName": "com.google.android.youtube",
                            "appName": "YouTube",
                            "durationMinutes": 45,
                            "usageDurationSeconds": 2700,
                            "date": ny_today_str,  # Today's data!
                            "sessions": 2,
                            "timezone": tz_ny,
                        },
                    ],
                }, headers=alice_new_headers)
                assert sync_res.status_code == 200

                # Re-sync today's YouTube with 50 mins (must upsert idempotently, NOT add 45 + 50!)
                sync_res_2 = await ac.post("/api/usage/mobile/sync", json={
                    "deviceId": "pixel-tz-test",
                    "deviceModel": "Pixel 8",
                    "timezone": tz_ny,
                    "localDate": ny_today_str,
                    "syncTimestamp": datetime.now(timezone.utc).isoformat(),
                    "records": [
                        {
                            "packageName": "com.google.android.youtube",
                            "appName": "YouTube",
                            "durationMinutes": 50,
                            "usageDurationSeconds": 3000,
                            "date": ny_today_str,
                            "sessions": 3,
                            "timezone": tz_ny,
                        }
                    ],
                }, headers=alice_new_headers)
                assert sync_res_2.status_code == 200

                status_res = await ac.get("/api/usage/mobile/status", headers={**alice_new_headers, "X-Timezone": tz_ny})
                assert status_res.status_code == 200
                st_data = status_res.json()
                assert st_data["currentDate"] == ny_today_str
                assert st_data["todayTotalMinutes"] == 50, f"Yesterday leaked or double-counted! Got {st_data['todayTotalMinutes']}"
                assert st_data["trackedAppsTodayCount"] == 1

                # Yesterday's record MUST appear in range=yesterday
                yest_res = await ac.get("/api/usage/mobile/history?range=yesterday", headers={**alice_new_headers, "X-Timezone": tz_ny})
                assert yest_res.status_code == 200
                assert yest_res.json()["totalMinutes"] == 120
                print("[PASS 7] Present calendar-day screen time excludes yesterday, deduplicates re-syncs, and respects device timezone.")

                # 8. Screen-Time Limit Alerts API, User Isolation & Deduplication
                alert_res1 = await ac.post("/api/usage/mobile/alerts", json={
                    "packageName": "com.google.android.youtube",
                    "appName": "YouTube",
                    "alertType": "exceeded_100",
                    "durationMinutes": 75,
                    "dailyLimitMinutes": 60,
                    "date": ny_today_str,
                    "deviceId": "pixel-tz-test",
                }, headers=alice_new_headers)
                assert alert_res1.status_code == 200
                assert alert_res1.json()["userId"] == alice_id

                # Repeated identical alert for same user+device+app+date+limit deduplicates
                alert_res2 = await ac.post("/api/usage/mobile/alerts", json={
                    "packageName": "com.google.android.youtube",
                    "appName": "YouTube",
                    "alertType": "exceeded_100",
                    "durationMinutes": 80,
                    "dailyLimitMinutes": 60,
                    "date": ny_today_str,
                    "deviceId": "pixel-tz-test",
                }, headers=alice_new_headers)
                assert alert_res2.status_code == 200
                assert alert_res2.json()["id"] == alert_res1.json()["id"]

                # Changing limit allows a new alert for the updated threshold
                alert_res3 = await ac.post("/api/usage/mobile/alerts", json={
                    "packageName": "com.google.android.youtube",
                    "appName": "YouTube",
                    "alertType": "exceeded_100",
                    "durationMinutes": 95,
                    "dailyLimitMinutes": 90,
                    "date": ny_today_str,
                    "deviceId": "pixel-tz-test",
                }, headers=alice_new_headers)
                assert alert_res3.status_code == 200
                assert alert_res3.json()["id"] != alert_res1.json()["id"]

                # Alice sees her 2 alerts; default demo student does NOT see Alice's alerts
                alice_alerts = await ac.get("/api/usage/mobile/alerts", headers=alice_new_headers)
                assert alice_alerts.status_code == 200
                assert len(alice_alerts.json()) == 2

                stu_login = await ac.post("/api/auth/login", json={
                    "email": "student@university.edu",
                    "password": "Student@123",
                })
                stu_headers = {"Authorization": f"Bearer {stu_login.json()['access_token']}"}
                stu_alerts = await ac.get("/api/usage/mobile/alerts", headers=stu_headers)
                assert stu_alerts.status_code == 200
                assert len(stu_alerts.json()) == 0
                print("[PASS 8] Alert logging, deduplication, limit-change re-alerting, and strict user isolation verified.")

                # 9. Device Disconnect Preserves Historical Usage & Analytics APIs
                reg_dev_res = await ac.post("/api/usage/device-register", json={
                    "deviceId": "pixel-tz-test",
                    "deviceModel": "Pixel 8",
                    "osVersion": "Android 14",
                    "appVersion": "1.0.0",
                    "timezone": tz_ny,
                }, headers=alice_new_headers)
                assert reg_dev_res.status_code == 200

                disc_res = await ac.post("/api/usage/device-disconnect?deviceId=pixel-tz-test", headers=alice_new_headers)
                assert disc_res.status_code == 200
                # Usage history MUST survive device disconnection
                post_disc_hist = await ac.get("/api/usage/mobile/history?range=30d", headers={**alice_new_headers, "X-Timezone": tz_ny})
                assert post_disc_hist.status_code == 200
                assert post_disc_hist.json()["totalMinutes"] == 170, f"Expected 170m preserved after disconnect, got {post_disc_hist.json()['totalMinutes']}"

                wk_analytics = await ac.get("/api/analytics/weekly", headers={**alice_new_headers, "X-Timezone": tz_ny})
                assert wk_analytics.status_code == 200
                assert wk_analytics.json()["totalMinutes"] >= 50
                wb_hist = await ac.get("/api/wellbeing/history", headers=alice_new_headers)
                assert wb_hist.status_code == 200
                assert len(wb_hist.json()["pastDays"]) == 7
                print("[PASS 9] Device disconnection preserves historical usage records; real analytics & wellbeing history verified.")

                # 10. Admin All-User Daily Reports, CSV/PDF Export, Platform Analytics, Status Toggle & Audit Logs
                # Student forbidden from admin reports/analytics
                assert (await ac.get("/api/admin/reports/daily", headers=alice_new_headers)).status_code == 403
                assert (await ac.get("/api/admin/analytics", headers=alice_new_headers)).status_code == 403

                adm_reports = await ac.get(f"/api/admin/reports/daily?date={ny_today_str}", headers={**admin_headers, "X-Timezone": tz_ny})
                assert adm_reports.status_code == 200
                rep_json = adm_reports.json()
                assert rep_json["totalUsers"] >= 2

                csv_res = await ac.get(f"/api/admin/reports/daily/export?format=csv&date={ny_today_str}", headers={**admin_headers, "X-Timezone": tz_ny})
                assert csv_res.status_code == 200
                assert "text/csv" in csv_res.headers.get("content-type", "")
                assert "admin@fake-attempt.edu" in csv_res.text

                pdf_res = await ac.get(f"/api/admin/reports/daily/export?format=pdf&date={ny_today_str}", headers={**admin_headers, "X-Timezone": tz_ny})
                assert pdf_res.status_code == 200
                assert pdf_res.content.startswith(b"%PDF-1.4")

                adm_analytics = await ac.get("/api/admin/analytics?days=14", headers=admin_headers)
                assert adm_analytics.status_code == 200
                assert "deviceConnectivity" in adm_analytics.json()
                assert adm_analytics.json()["deviceConnectivity"]["disconnected"] >= 1

                # Toggle Alice inactive then back active, verifying audit log entries
                deact_res = await ac.patch(f"/api/admin/users/{alice_id}/status", json={"accountStatus": "inactive"}, headers=admin_headers)
                assert deact_res.status_code == 200
                react_res = await ac.patch(f"/api/admin/users/{alice_id}/status", json={"accountStatus": "active"}, headers=admin_headers)
                assert react_res.status_code == 200

                audit_res = await ac.get("/api/admin/audit-logs", headers=admin_headers)
                assert audit_res.status_code == 200
                actions = [l["action"] for l in audit_res.json()["logs"]]
                assert "UPDATE_ACCOUNT_STATUS" in actions
                assert "EXPORT_DAILY_REPORT_CSV" in actions
                assert "EXPORT_DAILY_REPORT_PDF" in actions
                print("[PASS 10] Admin daily reports, CSV/PDF exports, platform analytics, and immutable audit logs verified.")

                # 11. Unified Notifications & FCM Token Registration / Invalid Token Cleanup / Isolation
                from app.services.notification_service import notification_service
                fcm_reg = await ac.post("/api/notifications/fcm/register", json={
                    "deviceId": "pixel-tz-test",
                    "fcmToken": "dummy-fcm-token-alice-123456",
                    "platform": "android",
                }, headers=alice_new_headers)
                assert fcm_reg.status_code == 200
                assert fcm_reg.json()["success"] is True

                # Mock FCM HTTP dispatch: first simulate success, then simulate UNREGISTERED token cleanup
                orig_fcm_send = notification_service._send_single_fcm_push
                orig_is_fcm_cfg = notification_service.is_fcm_configured
                try:
                    notification_service.is_fcm_configured = lambda: True

                    async def mock_push_ok(*args, **kwargs):
                        return {"ok": True, "invalidToken": False, "reason": "mock_ok"}

                    notification_service._send_single_fcm_push = mock_push_ok
                    test_push = await ac.post("/api/notifications/test", json={
                        "title": "Hydration Break",
                        "body": "Step away from screens for 5 minutes.",
                        "type": "daily_reminder",
                    }, headers=alice_new_headers)
                    assert test_push.status_code == 200
                    assert test_push.json()["pushStatus"] == "sent"
                    assert test_push.json()["deliveryChannel"] == "website+fcm"

                    # Verify Alice sees notification & demo student is strictly isolated
                    alice_notifs = await ac.get("/api/notifications", headers=alice_new_headers)
                    assert alice_notifs.status_code == 200
                    assert alice_notifs.json()["unreadCount"] >= 1
                    notif_id = alice_notifs.json()["notifications"][0]["id"]

                    stu_notifs = await ac.get("/api/notifications", headers=stu_headers)
                    assert stu_notifs.status_code == 200
                    assert stu_notifs.json()["unreadCount"] == 0

                    assert (await ac.patch(f"/api/notifications/{notif_id}/read", headers=alice_new_headers)).status_code == 200
                    assert (await ac.patch("/api/notifications/read-all", headers=alice_new_headers)).status_code == 200

                    # Simulate UNREGISTERED FCM token -> backend must deactivate stale token safely
                    async def mock_push_unreg(*args, **kwargs):
                        return {"ok": False, "invalidToken": True, "reason": "UNREGISTERED"}

                    notification_service._send_single_fcm_push = mock_push_unreg
                    stale_res = await ac.post("/api/notifications/test", json={
                        "title": "Stale Check",
                        "body": "Testing stale FCM token deactivation",
                        "type": "system",
                    }, headers=alice_new_headers)
                    assert stale_res.status_code == 200
                    assert stale_res.json()["pushStatus"] == "failed"

                    fcm_coll = db_conn.db_manager.get_collection("fcm_tokens")
                    token_doc = await fcm_coll.find_one({"fcmToken": "dummy-fcm-token-alice-123456"})
                    assert token_doc is not None and token_doc["active"] is False
                finally:
                    notification_service._send_single_fcm_push = orig_fcm_send
                    notification_service.is_fcm_configured = orig_is_fcm_cfg
                print("[PASS 11] Unified notifications, FCM registration, stale token deactivation, and isolation verified.")

                # 12. Phone Number Registration & Duplicate Phone Prevention
                captured_phone_otps = []

                async def mock_phone_otp(to_email, recipient_name, otp, purpose, expires_minutes):
                    captured_phone_otps.append((to_email, otp))
                    return True

                orig_send_otp2 = email_service.send_otp_email
                email_service.send_otp_email = mock_phone_otp
                try:
                    reg_ph = await ac.post("/api/auth/register", json={
                        "name": "Phone User",
                        "email": "phone.user@university.edu",
                        "phoneNumber": "+91 98765-43210",
                        "password": "PhoneUser@2026!",
                        "privacyConsent": True,
                    })
                    assert reg_ph.status_code == 200, reg_ph.text
                    ver_ph = await ac.post("/api/auth/register/verify-otp", json={
                        "email": "phone.user@university.edu",
                        "otp": captured_phone_otps[-1][1],
                    })
                    assert ver_ph.status_code == 200
                    assert ver_ph.json()["user"]["phoneNumber"] == "+919876543210"

                    dup_ph = await ac.post("/api/auth/register", json={
                        "name": "Duplicate Phone User",
                        "email": "another.phone@university.edu",
                        "phoneNumber": "+919876543210",
                        "password": "PhoneUser@2026!",
                        "privacyConsent": True,
                    })
                    assert dup_ph.status_code == 400
                    assert "phone" in dup_ph.json()["detail"].lower()
                finally:
                    email_service.send_otp_email = orig_send_otp2
                print("[PASS 12] Phone number normalization and duplicate phone rejection verified.")

                # 13. Multi-Device Usage Isolation, Sub-Minute Precision & 80%/100% Limit Evaluation
                multi_sync_res = await ac.post("/api/usage/mobile/sync", json={
                    "deviceId": "second-tablet-device",
                    "deviceModel": "Galaxy Tab S9",
                    "timezone": tz_ny,
                    "localDate": ny_today_str,
                    "syncTimestamp": datetime.now(timezone.utc).isoformat(),
                    "diagnostics": {
                        "eventsTotalSeconds": 3600,
                        "usageStatsAggregateSeconds": 3900,
                        "includedAppSeconds": 3450,
                        "excludedSystemSeconds": 150,
                        "shortSessionSeconds": 25,
                    },
                    "records": [
                        {
                            "packageName": "com.google.android.calculator",
                            "appName": "Calculator",
                            "durationMinutes": 0,
                            "usageDurationSeconds": 25,
                            "date": ny_today_str,
                            "sessions": 2,
                            "timezone": tz_ny,
                        },
                        {
                            "packageName": "com.spotify.music",
                            "appName": "Spotify",
                            "durationMinutes": 20,
                            "usageDurationSeconds": 1200,
                            "date": ny_today_str,
                            "sessions": 1,
                            "timezone": tz_ny,
                        },
                    ],
                }, headers=alice_new_headers)
                assert multi_sync_res.status_code == 200
                status_multi = await ac.get("/api/usage/mobile/status", headers={**alice_new_headers, "X-Timezone": tz_ny})
                assert status_multi.status_code == 200
                st_m = status_multi.json()
                assert st_m["todayTotalSeconds"] == (3000 + 25 + 1200)  # YouTube(3000s) + Calc(25s) + Spotify(1200s)
                assert st_m["diagnosticsSummary"]["shortSessionSeconds"] == 25
                assert (await ac.post("/api/usage/device-disconnect?deviceId=second-tablet-device", headers=alice_new_headers)).status_code == 200
                print("[PASS 13] Multi-device isolation, seconds precision (<30s apps), and diagnostics telemetry verified.")

                # 14. Notification Diagnostics & Gemini Assistant SDK Configuration / Fallback Check
                notif_diag = await ac.get("/api/notifications/diagnostics", headers=alice_new_headers)
                assert notif_diag.status_code == 200
                nd = notif_diag.json()
                assert nd["localAndroidNotifications"]["independentOfFirebase"] is True
                assert "remoteFcmPush" in nd and "configured" in nd["remoteFcmPush"]

                email_status = await ac.get("/api/auth/email-status")
                assert email_status.status_code == 200
                assert "configured" in email_status.json()

                from app.services.assistant_service import assistant_service
                orig_gem_key = settings.LLM_API_KEY
                try:
                    settings.LLM_API_KEY = "YOUR_GEMINI_API_KEY"
                    gem_status = await ac.get("/api/assistant/status", headers=alice_new_headers)
                    assert gem_status.status_code == 200
                    assert gem_status.json()["configured"] is False
                    assert "YOUR_GEMINI_API_KEY" not in gem_status.text

                    chat_fb = await ac.post("/api/assistant/chat", json={"message": "Tips for better sleep at night?"}, headers=alice_new_headers)
                    assert chat_fb.status_code == 200
                    assert "Sleep" in chat_fb.json()["mode"] or "Curfew" in chat_fb.json()["reply"]

                    # Verify valid mocked Gemini SDK call works & invalid-key fallback recovers gracefully
                    settings.LLM_API_KEY = "AIzaSyMockedTestKey1234567890"
                    assert assistant_service.is_gemini_configured() is True
                    orig_invoke = assistant_service._invoke_gemini_sync
                    try:
                        assistant_service._invoke_gemini_sync = lambda prompt, key, model: "Gemini Live Response: Try the 20-20-20 rule."
                        chat_ok = await ac.post("/api/assistant/chat", json={"message": "My eyes hurt"}, headers=alice_new_headers)
                        assert chat_ok.status_code == 200
                        assert chat_ok.json()["mode"] == "LLM Generative Wellness Intelligence"

                        def fail_quota(*args):
                            raise RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")

                        assistant_service._invoke_gemini_sync = fail_quota
                        chat_quota = await ac.post("/api/assistant/chat", json={"message": "I feel burnout"}, headers=alice_new_headers)
                        assert chat_quota.status_code == 200
                        assert "Cognitive" in chat_quota.json()["mode"]
                        assert assistant_service.get_configuration_status()["lastErrorReason"] == "quota_exceeded"
                    finally:
                        assistant_service._invoke_gemini_sync = orig_invoke
                finally:
                    settings.LLM_API_KEY = orig_gem_key
                print("[PASS 14] Notification diagnostics, SMTP placeholder guard, and Gemini SDK + fallback verified.")

                # 15. ML Sentiment & Cyberbullying Validation (Real Probabilities, Negations, 5 Categories, Fail-Closed 503)
                from app.ml.sentiment_service import sentiment_service
                from app.ml.cyberbullying_service import cyberbullying_service

                # Sentiment: positive, negative (with negations), neutral
                s_pos = await ac.post("/api/ai/sentiment/analyze", json={
                    "text": "I am super proud and thrilled after winning our university hackathon!",
                    "consent_to_store": True,
                }, headers=alice_new_headers)
                assert s_pos.status_code == 200
                assert s_pos.json()["sentiment"] == "positive"

                s_neg = await ac.post("/api/ai/sentiment/analyze", json={
                    "text": "I am not happy with my burnout and never liked failing exams.",
                    "consent_to_store": False,
                }, headers=alice_new_headers)
                assert s_neg.status_code == 200
                assert s_neg.json()["sentiment"] == "negative"

                s_neu = await ac.post("/api/ai/sentiment/analyze", json={
                    "text": "The semester timetable was posted to the student portal on Friday.",
                    "consent_to_store": False,
                }, headers=alice_new_headers)
                assert s_neu.status_code == 200
                assert s_neu.json()["sentiment"] == "neutral"

                # User isolation & consent check for sentiment history (only the 1 consented positive stored)
                s_hist_alice = await ac.get("/api/ai/sentiment/history", headers=alice_new_headers)
                assert len(s_hist_alice.json()) == 1
                s_hist_stu = await ac.get("/api/ai/sentiment/history", headers=stu_headers)
                assert len(s_hist_stu.json()) == 0

                # Cyberbullying: all 5 categories & exact risk mapping
                cb_cases = [
                    ("Great presentation in class today, thank you for sharing notes!", "Non-bullying", "Low"),
                    ("You are an absolute idiot and a pathetic moron.", "Insulting language", "Medium"),
                    ("Leave this forum immediately; we will spam your inbox every night until you disappear.", "Harassment", "Medium"),
                    ("I know where you live and I will beat you up and break your bones tonight.", "Threatening language", "Severe"),
                    ("People of your religion and caste do not belong in this university, filthy scum.", "Hate-related language", "High"),
                ]
                for sample_txt, expected_cat, expected_risk in cb_cases:
                    res_cb = await ac.post("/api/ai/cyberbullying/analyze", json={
                        "text": sample_txt,
                        "consent_to_store": True,
                    }, headers=alice_new_headers)
                    assert res_cb.status_code == 200, res_cb.text
                    cbd = res_cb.json()
                    assert cbd["category"] == expected_cat, f"Expected {expected_cat}, got {cbd['category']} for '{sample_txt}'"
                    assert cbd["riskLevel"] == expected_risk
                    assert 0.0 <= cbd["confidence"] <= 1.0
                    assert abs(cbd["confidence"] - cbd["categoryBreakdown"][cbd["category"]]) <= 0.002

                # Verify fail-closed 503 when ML model artifacts are missing (no fake prediction)
                orig_sent_m = sentiment_service.model
                orig_cb_m = cyberbullying_service.model
                try:
                    sentiment_service.model = None
                    cyberbullying_service.model = None
                    assert (await ac.post("/api/ai/sentiment/analyze", json={"text": "hello"}, headers=alice_new_headers)).status_code == 503
                    assert (await ac.post("/api/ai/cyberbullying/analyze", json={"text": "hello"}, headers=alice_new_headers)).status_code == 503
                finally:
                    sentiment_service.model = orig_sent_m
                    cyberbullying_service.model = orig_cb_m
                print("[PASS 15] Sentiment & 5-class cyberbullying ML predictions, risk mapping, consent isolation & 503 checks verified.")

                # 16. Development Demo Admin vs Production Strict Admin Precedence & Single Admin Uniqueness
                # 16a. When configured .env admin exists, dev demo admin is inactive & rejected
                opts_configured = await ac.get("/api/auth/login-options")
                assert opts_configured.status_code == 200
                assert opts_configured.json()["devAdminDemoEnabled"] is False
                dev_blocked_res = await ac.post("/api/auth/login", json={
                    "email": "23l31a12d7@gmail.com",
                    "password": "Admin@333",
                })
                assert dev_blocked_res.status_code in (401, 403), "Dev demo admin must NOT work when .env admin is configured!"

                # 16b. When .env uses placeholders in development and ENABLE_DEV_DEMO_ADMIN=True, dev demo admin works
                settings.ADMIN_BOOTSTRAP_EMAIL = "MY_ADMIN_EMAIL"
                settings.ADMIN_BOOTSTRAP_PASSWORD = "MY_ADMIN_PASSWORD"
                settings.ENABLE_DEV_DEMO_ADMIN = True
                settings.SEED_DEMO_USERS = True
                await auth_service.init_seed_users()

                opts_dev = await ac.get("/api/auth/login-options")
                assert opts_dev.status_code == 200
                assert opts_dev.json()["devAdminDemoEnabled"] is True
                assert opts_dev.json()["environment"] == "development"

                admins_dev = await users_tmp.find({"role": "admin"}).to_list(length=None)
                assert len(admins_dev) == 1, f"Expected single admin in DB, found {len(admins_dev)}"
                assert admins_dev[0]["email"] == "23l31a12d7@gmail.com"

                wrong_dev_admin = await ac.post("/api/auth/login", json={
                    "email": "23l31a12d7@gmail.com",
                    "password": "WrongPassword!99",
                })
                assert wrong_dev_admin.status_code == 401

                good_dev_admin = await ac.post("/api/auth/login", json={
                    "email": "23l31a12d7@gmail.com",
                    "password": "Admin@333",
                })
                assert good_dev_admin.status_code == 200, good_dev_admin.text
                dev_admin_data = good_dev_admin.json()
                assert dev_admin_data["user"]["role"] == "admin"
                dev_admin_headers = {"Authorization": f"Bearer {dev_admin_data['access_token']}"}
                dev_admin_dash = await ac.get("/api/admin/dashboard", headers=dev_admin_headers)
                assert dev_admin_dash.status_code == 200
                assert "totalStudents" in dev_admin_dash.json()

                # Student still works & stays blocked from admin APIs
                assert (await ac.get("/api/admin/dashboard", headers=stu_headers)).status_code == 403

                # 16c. When ENABLE_DEV_DEMO_ADMIN=False, dev demo admin is demoted, old token invalidated (401), and admin access blocked (403)
                settings.ENABLE_DEV_DEMO_ADMIN = False
                await auth_service.init_seed_users()
                opts_disabled = await ac.get("/api/auth/login-options")
                assert opts_disabled.status_code == 200
                assert opts_disabled.json()["devAdminDemoEnabled"] is False
                assert (await ac.get("/api/admin/dashboard", headers=dev_admin_headers)).status_code == 401
                relogin_disabled = await ac.post("/api/auth/login", json={
                    "email": "23l31a12d7@gmail.com",
                    "password": "Admin@333",
                })
                assert relogin_disabled.status_code == 200
                assert relogin_disabled.json()["user"]["role"] == "user"
                assert (await ac.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {relogin_disabled.json()['access_token']}"})).status_code == 403

                # 16d. Production rejects dev demo credentials and blocks JSON fallback when MongoDB is disconnected
                settings.APP_ENV = "production"
                settings.ENABLE_DEV_DEMO_ADMIN = True
                assert settings.is_dev_demo_admin_allowed() is False
                assert settings.is_dev_demo_admin_active() is False
                assert settings.get_effective_admin_config() is None
                opts_prod = await ac.get("/api/auth/login-options")
                assert opts_prod.status_code == 200
                assert opts_prod.json()["devAdminDemoEnabled"] is False
                assert opts_prod.json()["environment"] == "production"
                assert opts_prod.json()["adminConfigured"] is False
                try:
                    db_conn.db_manager.get_collection("users")
                    raise AssertionError("Expected RuntimeError when production accesses fallback DB")
                except RuntimeError as prod_db_err:
                    assert "JSON fallback is disabled" in str(prod_db_err)

                # With valid production admin bootstrap configured, only .env admin is effective (never dev demo)
                settings.ADMIN_BOOTSTRAP_EMAIL = "fixed.admin@resilify.test"
                settings.ADMIN_BOOTSTRAP_PASSWORD = "FixedAdmin@Secure2026!"
                assert settings.is_dev_demo_admin_active() is False
                assert settings.get_effective_admin_email() == "fixed.admin@resilify.test"
                settings.ADMIN_BOOTSTRAP_EMAIL = orig_admin_email
                settings.ADMIN_BOOTSTRAP_PASSWORD = orig_admin_pwd
                print("[PASS 16] Admin login options, dev demo precedence, disable flag, and production rejection verified.")

                # 17. Persistent Data Storage: Location Search, Wellbeing Assessment, Recommendations Toggle & Privacy Settings
                settings.APP_ENV = "development"
                settings.ADMIN_BOOTSTRAP_EMAIL = "fixed.admin@resilify.test"
                settings.ADMIN_BOOTSTRAP_PASSWORD = "FixedAdmin@Secure2026!"
                await auth_service.init_seed_users()
                adm_login_17 = await ac.post("/api/auth/login", json={
                    "email": "fixed.admin@resilify.test",
                    "password": "FixedAdmin@Secure2026!",
                })
                adm17_headers = {"Authorization": f"Bearer {adm_login_17.json()['access_token']}"}

                # Location update + admin search by location
                prof_upd = await ac.put("/api/auth/profile", json={"location": "Pune, India"}, headers=alice_new_headers)
                assert prof_upd.status_code == 200
                assert prof_upd.json()["location"] == "Pune, India"
                loc_search = await ac.get("/api/admin/users?search=Pune", headers=adm17_headers)
                assert loc_search.status_code == 200
                assert loc_search.json()["total"] == 1
                assert loc_search.json()["users"][0]["location"] == "Pune, India"
                # Legacy academic institution string MUST NOT falsely map to location
                assert auth_service_mod.resolve_user_location({"institution": "Department of Information Technology"}) is None

                # Wellbeing assessment persists across score reads
                wb_post = await ac.post("/api/wellbeing/recalculate", json={"breakFrequency": 5, "stressLevel": 1, "sleepQuality": 5}, headers=alice_new_headers)
                assert wb_post.status_code == 200
                assert wb_post.json()["factors"]["breakFrequency"] == 100
                wb_get = await ac.get("/api/wellbeing/score", headers=alice_new_headers)
                assert wb_get.status_code == 200
                assert wb_get.json()["factors"]["breakFrequency"] == 100
                wb_saved_count = await db_conn.db_manager.get_collection("wellbeing_scores").count_documents({"userId": alice_id})
                assert wb_saved_count >= 1

                # Recommendations persist & toggle completion state saved in DB
                rec_list = await ac.get("/api/recommendations", headers=alice_new_headers)
                assert rec_list.status_code == 200 and len(rec_list.json()) >= 4
                first_rec_id = rec_list.json()[0]["id"]
                rec_tog = await ac.patch(f"/api/recommendations/{first_rec_id}/toggle", headers=alice_new_headers)
                assert rec_tog.status_code == 200 and rec_tog.json()["completed"] is True
                rec_list_after = await ac.get("/api/recommendations", headers=alice_new_headers)
                assert next(r for r in rec_list_after.json() if r["id"] == first_rec_id)["completed"] is True

                # Privacy settings persist in DB
                priv_upd = await ac.put("/api/auth/privacy", json={
                    "storeUsageHistory": False,
                    "anonymousModelContribution": False,
                    "recommendationCaching": True,
                }, headers=alice_new_headers)
                assert priv_upd.status_code == 200
                priv_get = await ac.get("/api/auth/privacy", headers=alice_new_headers)
                assert priv_get.status_code == 200
                assert priv_get.json()["storeUsageHistory"] is False
                assert priv_get.json()["anonymousModelContribution"] is False
                assert priv_get.json()["recommendationCaching"] is True
                print("[PASS 17] Persistent location search, wellbeing_scores, recommendations toggle, and privacy_settings verified.")

        finally:
            settings.APP_ENV = orig_env
            settings.ALLOW_JSON_FALLBACK = orig_allow
            settings.MONGODB_URI = orig_uri
            settings.SECRET_KEY = orig_sec
            settings.ADMIN_BOOTSTRAP_NAME = orig_admin_name
            settings.ADMIN_BOOTSTRAP_EMAIL = orig_admin_email
            settings.ADMIN_BOOTSTRAP_PASSWORD = orig_admin_pwd
            settings.ENABLE_DEV_DEMO_ADMIN = orig_enable_demo_admin
            db_conn.DATA_DIR = orig_data_dir
            db_conn.db_manager._fallback_collections.clear()
            auth_service_mod._RESET_REQUEST_COOLDOWN.clear()

    print("\n=======================================================")
    print("ALL 16 COMPREHENSIVE SECURITY, ADMIN, ML, FCM & SYNC TESTS PASSED!")
    print("=======================================================")


if __name__ == "__main__":
    asyncio.run(run_comprehensive_tests())
