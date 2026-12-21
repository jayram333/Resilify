# RESILIFY — Backend Environment, Gemini AI, SMTP OTP & Firebase Configuration Guide

> **Security Note:** Never commit `backend/.env`, `firebase-service-account.json`, or `android-app/app/google-services.json` to Git. All secrets stay strictly in `backend/.env` and are never exposed to the React frontend or Android APK.

---

## 1. Development vs Production Modes

RESILIFY reads configuration from `backend/.env` using `pydantic-settings` and `pathlib`.

- **Development Mode (`APP_ENV=development`)**
  - Allows optional local development JSON fallback if MongoDB is temporarily unreachable (`ALLOW_JSON_FALLBACK=true` by default in dev).
  - Enables localhost and local LAN CORS origins (`http://localhost:5173`, `http://127.0.0.1:5173`, plus configured LAN origins).
  - Seeds development demo student/admin accounts when enabled (`SEED_DEMO_USERS=true`).

- **Production Mode (`APP_ENV=production`)**
  - Enforces strict startup validation (`validate_runtime_security()` in `backend/app/core/config.py`):
    - `SECRET_KEY` must be a non-placeholder random secret of at least 24 characters.
    - `MONGODB_URI` must point to a valid MongoDB Atlas / MongoDB server (JSON fallback is disabled unless explicitly overridden).
    - `DATABASE_NAME` must be non-empty (`digital_wellbeing_db`).
  - Disable demo seeding (`SEED_DEMO_USERS=false`) and restrict CORS to HTTPS origins only.
  - Create initial admin accounts strictly via server-side bootstrap (`ADMIN_BOOTSTRAP_EMAIL`, `ADMIN_BOOTSTRAP_PASSWORD`), never via public registration.

---

## 2. MongoDB Atlas Configuration

```env
MONGODB_URI=mongodb+srv://<USERNAME>:<PASSWORD>@<CLUSTER>.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=digital_wellbeing_db
```
- Uses the official PyMongo Async client (`pymongo.AsyncMongoClient`), verified at startup with `await client.admin.command("ping")`.
- Check `/api/health` to confirm `"database": "mongodb"` and `"databaseConnected": true`.

---

## 3. Gemini AI Configuration (Google Gen AI SDK)

RESILIFY uses the official `google-genai` Python SDK on the backend only (`backend/app/services/assistant_service.py`).

1. Visit Google AI Studio: **https://aistudio.google.com/apikey**
2. Create an API key for your Google project.
3. Add it to `backend/.env`:
   ```env
   GEMINI_API_KEY=your_real_gemini_api_key
   GEMINI_MODEL=gemini-2.5-flash
   ```
4. If `GEMINI_API_KEY` is unset, left as a placeholder, invalid, or rate-limited, the assistant automatically falls back to the built-in Evidence-Based Resilience Knowledge Base.
5. Check configuration readiness safely (without exposing keys) via `GET /api/assistant/status` (authenticated) or `"geminiConfigured"` on `GET /api/health`.

---

## 4. Email OTP Configuration (SMTP / Gmail App Password)

RESILIFY sends **6-digit hashed OTPs** (5-minute expiry, 60-second resend cooldown, max 5 attempts, single-use) via **email** for student registration and password recovery.
> Note: The optional `phoneNumber` field collected during registration is stored on the user profile and checked for duplicates; OTP delivery in this project uses **email** (not SMS). Adding SMS OTP later requires a separate SMS provider integration.

### Example Gmail SMTP Setup (Using Gmail App Password)
Do **not** use your normal Gmail login password. Instead:
1. Enable **2-Step Verification** on your Google Account.
2. Open **Google Account -> Security -> App passwords** and generate a 16-character App Password for Mail.
3. Set these variables in `backend/.env`:
   ```env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your.email@gmail.com
   SMTP_PASSWORD=your_16_char_app_password
   SMTP_FROM_EMAIL=your.email@gmail.com
   SMTP_FROM_NAME=Resilify Security
   SMTP_USE_TLS=true
   SMTP_USE_SSL=false
   ```
   (For implicit SSL on port `465`, use `SMTP_PORT=465`, `SMTP_USE_SSL=true`, `SMTP_USE_TLS=false`.)

---

## 5. Firebase Cloud Messaging (FCM) Setup

- Local Android limit alerts (80% warning & 100% exceeded notifications via `NotificationHelper` + WorkManager) work **locally without Firebase**.
- Remote server-triggered Android push notifications require both:
  1. `android-app/app/google-services.json` (downloaded from Firebase Console for package `com.resilify.mobile`)
  2. Service account credentials in `backend/.env`:
     ```env
     FIREBASE_CREDENTIALS_PATH=firebase-service-account.json
     FIREBASE_PROJECT_ID=your-firebase-project-id
     ```
- See [FIREBASE_FCM_SETUP.md](file:///c:/Users/pulak/OneDrive/Desktop/final/backend/FIREBASE_FCM_SETUP.md) for full step-by-step instructions and `GET /api/notifications/diagnostics` to verify local vs website vs remote FCM readiness.

---

## 6. Single Fixed Bootstrap Administrator Account

RESILIFY enforces **one fixed administrator identity** configured exclusively via `backend/.env`:

```env
ADMIN_BOOTSTRAP_NAME=System Administrator
ADMIN_BOOTSTRAP_EMAIL=MY_ADMIN_EMAIL
ADMIN_BOOTSTRAP_PASSWORD=MY_ADMIN_PASSWORD
```
- Only the user whose email matches `ADMIN_BOOTSTRAP_EMAIL` can hold `role="admin"` and access `/api/admin/*`.
- Legacy demo admins or unauthorized `role="admin"` accounts are safely demoted to `student` on startup without deleting any user records, and MongoDB enforces a partial unique index (`idx_single_admin_unique`) on `role="admin"`.
- The configured administrator cannot be deleted, deactivated, demoted, password-reset via public OTP, or modified through `/api/auth/profile`. Changing admin credentials requires updating `backend/.env` and restarting the backend.

