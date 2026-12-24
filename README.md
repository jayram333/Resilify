# RESILIFY

**AI-Powered Digital Wellbeing and Social Media Resilience Platform**

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 18](https://img.shields.io/badge/Frontend-React%2018%20%2B%20Vite-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind%20CSS-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Kotlin](https://img.shields.io/badge/Android-Kotlin%20(API%2026%2B)-7F52FF?logo=kotlin&logoColor=white)](https://kotlinlang.org)
[![MongoDB](https://img.shields.io/badge/Database-MongoDB%20Atlas%20%2F%20PyMongo%20Async-47A248?logo=mongodb&logoColor=white)](https://www.mongodb.com)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn%20%2B%20Joblib-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org)

RESILIFY is a full-stack digital wellbeing, screen-time telemetry, and social media resilience system combining a native Android tracking application (`com.resilify.mobile`), a React + Vite analytics web dashboard, a FastAPI backend, MongoDB Atlas persistence, and NLP machine learning classifiers.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Key Features](#4-key-features)
5. [System Architecture](#5-system-architecture)
6. [Technology Stack](#6-technology-stack)
7. [Project Directory Structure](#7-project-directory-structure)
8. [How the Application Works](#8-how-the-application-works)
9. [Android Application Setup](#9-android-application-setup)
10. [Frontend Setup](#10-frontend-setup)
11. [Backend Setup](#11-backend-setup)
12. [Database Configuration](#12-database-configuration)
13. [Environment Variables Configuration](#13-environment-variables-configuration)
14. [Machine Learning Components](#14-machine-learning-components)
15. [API Documentation](#15-api-documentation)
16. [Authentication and Security](#16-authentication-and-security)
17. [Notification System](#17-notification-system)
18. [Screen-Time Monitoring and Analytics](#18-screen-time-monitoring-and-analytics)
19. [Admin Dashboard](#19-admin-dashboard)
20. [Deployment Instructions](#20-deployment-instructions)
21. [How to Run the Complete Project](#21-how-to-run-the-complete-project)
22. [Screenshots](#22-screenshots)
23. [Future Enhancements](#23-future-enhancements)
24. [Contributing](#24-contributing)
25. [License](#25-license)

---

## 1. Project Overview

RESILIFY helps everyday users, working professionals, and students understand device usage habits, monitor per-app daily limits, detect harmful or abusive online interactions via NLP models, and track a transparent 0–100 digital wellbeing index.

Rather than relying on intrusive content surveillance, screen-time collection on Android uses explicit OS-gated `UsageStatsManager` / `UsageEvents` foreground telemetry, while text analysis stores history only when the user enables consent.

---

## 2. Problem Statement

Unstructured smartphone and social media use contributes to digital fatigue, fragmented attention, sleep disruption, and exposure to toxic online interactions. Existing built-in device timers provide basic local totals without cross-platform resilience analytics, abusive-message screening, or customizable multi-factor behavioral scoring, while opaque wellness apps frequently mix unverified claims with invasive tracking.

---

## 3. Project Objectives

- Collect accurate, timezone-aware present-day foreground application usage from Android (`UsageStatsManager` + `UsageEvents`) without reading in-app messages, keystrokes, or screenshots.
- Sync per-app screen time idempotently to FastAPI and MongoDB Atlas, including offline Room caching and retry via WorkManager.
- Enforce user-configured per-app daily limits with local native Android alerts and optional Firebase Cloud Messaging (FCM) + website notifications.
- Provide verified NLP sentiment classification and 5-class cyberbullying detection backed by serialized `scikit-learn` models.
- Compute a transparent, documented 5-factor Digital Wellbeing Score (0–100) and non-diagnostic behavioral recommendations.
- Secure accounts with Email OTP verification, OTP password recovery, PBKDF2-HMAC-SHA256 unique-salt password hashing, JWT `tokenVersion` revocation, and single-administrator RBAC governance.

---

## 4. Key Features

### Web Dashboard Views (`frontend/src/pages/`)
1. **Landing Page (`/`)**: Platform overview, non-diagnostic methodology overview, and portals for User Login, Admin Login, and Registration.
2. **User Registration (`/register`)**: Full Name, Email Address, optional Phone Number, optional Location, strong password rules, voluntary privacy consent, and 6-digit Email OTP verification with countdown and resend cooldown.
3. **User & Admin Login (`/login`, `/admin/login`)**: Clean role-segmented portal supporting User Login and server-verified Admin Login (`AdminDashboardPage` is strictly unlocked only after backend role confirmation).
4. **Forgot Password (`/forgot-password`)**: 3-step recovery using Email OTP verification, single-use reset token authorization, and automatic invalidation of prior JWT sessions.
5. **User Dashboard (`/dashboard`)**: Live KPIs, daily/weekly screen-time charts (Recharts), platform consumption breakdown, sentiment/cyberbullying stats, device sync status, and limit warnings.
6. **Usage Tracker (`/usage`)**: Android device pairing (login or 6-digit pairing code), today's per-app breakdown, sync diagnostics telemetry, per-app daily limit management, alert history, 7/30-day & custom date history, manual usage fallback form, and mobile data purge controls.
7. **AI Sentiment Analysis (`/sentiment`)**: Positive/neutral/negative classification with model confidence scores, probability breakdown, actionable feedback, and consent-gated MongoDB history.
8. **Cyberbullying Shield (`/cyberbullying`)**: 5-class classifier (`Non-bullying`, `Insulting language`, `Harassment`, `Threatening language`, `Hate-related language`) with risk level, confidence, model limitation notice, de-escalation guidance, and public support helplines (`1930`, `14416`, `iCall 9152987821`).
9. **Digital Wellbeing Score (`/wellbeing`)**: Deterministic 0–100 weighted index and interactive self-check form persisted in `wellbeing_scores`.
10. **AI Recommendations (`/recommendations`)**: Personalized habit interventions with persistent completion toggles stored in `recommendations`.
11. **Analytics & Reports (`/analytics`)**: 7-day and 30-day longitudinal charts with one-click ReportLab PDF report download.
12. **Digital Wellness Assistant (`/assistant`)**: Gemini LLM integration (`google-genai`) when `GEMINI_API_KEY` is configured and reachable, with automatic fallback to an evidence-based rule knowledge base.
13. **User Profile (`/profile`)**: Profile updates (Full Name, Location, Daily Max Screen-Time Goal, Password) persisted in MongoDB; Administrator identity remains locked to server environment configuration.
14. **Privacy Settings (`/privacy`)**: MongoDB-persisted consent controls (`privacy_settings`) and full account + associated data deletion (`DELETE /api/auth/delete-account`).
15. **Admin Dashboard (`/admin`)**: Real MongoDB oversight overview, searchable/paginated user directory (with email/phone/location filters, verification & account status), per-user inspection modal, all-user daily CSV/PDF exports, platform timeline charts, unified push broadcast, and immutable audit logs.

---

## 5. System Architecture

```mermaid
flowchart LR
    subgraph Android["Android Client (android-app)"]
        USM["UsageStatsManager + UsageEvents"]
        FSA["ForegroundSessionAggregator"]
        ROOM["Room Offline Cache"]
        WM["WorkManager (15m Sync & Limit Monitor)"]
        NOTIF["Native Notifications + FCM"]
        USM --> FSA --> WM
        WM <--> ROOM
        WM --> NOTIF
    end

    subgraph Web["React + Vite Web App (frontend)"]
        UI["15 Responsive Views (Tailwind + Recharts)"]
        AX["Axios Client (JWT + X-Timezone)"]
        UI --> AX
    end

    subgraph Backend["FastAPI Server (backend/app)"]
        API["REST Routers (/api/*)"]
        AUTH["Auth & OTP Security + RBAC"]
        USAGE["Usage, Limits & Alert Service"]
        ML["NLP Models (Sentiment & Cyberbullying)"]
        LLM["Gemini SDK + Knowledge Fallback"]
        FCM["Unified Notification Dispatcher"]
        PDF["ReportLab / PDF Generator"]
        API --> AUTH & USAGE & ML & LLM & FCM & PDF
    end

    subgraph Data["Persistence & External Services"]
        MONGO[("MongoDB Atlas (PyMongo Async)")]
        FALLBACK[("JSON Dev Fallback Store")]
        SMTP["SMTP Email Server (OTPs)"]
        FIREBASE["Firebase Cloud Messaging"]
        GEMINI["Google Gemini API"]
    end

    WM -->|"HTTPS / JSON (JWT)"| API
    AX -->|"HTTPS / JSON (JWT)"| API
    API --> MONGO
    API -.->|"Dev only if ALLOW_JSON_FALLBACK=true"| FALLBACK
    AUTH --> SMTP
    FCM --> FIREBASE
    LLM --> GEMINI
```

---

## 6. Technology Stack

| Layer | Technologies Used |
|---|---|
| **Web Frontend** | React 18, Vite 5, Tailwind CSS 3, React Router DOM 6, Axios, Recharts, Lucide React |
| **Android Client (`android-app`)** | Kotlin, Jetpack Room (KSP), WorkManager, Retrofit 2 + OkHttp, Kotlin Coroutines, Material Design 3, UsageStatsManager, UsageEvents, Firebase Cloud Messaging |
| **Android Companion (`android-companion`)** | Kotlin, ViewBinding, WorkManager, Retrofit 2, Jetpack Security Crypto, UsageStatsManager |
| **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings, `python-jose` (JWT), `bcrypt` / PBKDF2-HMAC-SHA256, `httpx`, ReportLab |
| **Machine Learning** | `scikit-learn` (`TfidfVectorizer` + `LogisticRegression` / `FeatureUnion`), `numpy`, `joblib` (runtime); `pandas`, `nltk` (offline training) |
| **AI & Messaging** | `google-genai` (Gemini API), `firebase-admin` / FCM HTTP v1, Python `smtplib` (STARTTLS / SSL) |
| **Database** | MongoDB Atlas via official PyMongo Async (`AsyncMongoClient`, `pymongo>=4.13,<5`, `dnspython`) + development-only JSON fallback |

---

## 7. Project Directory Structure

```text
final/
├── android-app/                          # Primary native Android app (com.resilify.mobile)
│   ├── app/
│   │   ├── build.gradle.kts              # Room, WorkManager, Retrofit, FCM, Kotlin 1.9.22
│   │   └── src/main/java/com/resilify/mobile/
│   │       ├── data/api/                 # ApiService, AuthInterceptor, RetrofitClient
│   │       ├── data/local/               # AppDatabase, DAOs, Room entities
│   │       ├── data/model/               # Auth, Pairing, Sync, Usage, Diagnostics DTOs
│   │       ├── data/repository/          # AuthRepository, UsageRepository
│   │       ├── notifications/            # FcmTokenManager, ResilifyFirebaseMessagingService
│   │       ├── sync/                     # BootReceiver, UsageSyncWorker
│   │       ├── tracking/                 # UsageStatsHelper, ForegroundSessionAggregator, AppLimitMonitor, NotificationHelper
│   │       └── ui/                       # Welcome, Auth, Permission, Dashboard, AppUsage, SyncStatus, Settings
│   └── gradle/libs.versions.toml
├── android-companion/                    # Lightweight companion module (com.resilify.ai.companion)
├── backend/                              # Vercel-compatible FastAPI Root Directory
│   ├── app/
│   │   ├── api/                          # auth, usage, ai, wellbeing, recommendations, analytics, assistant, notifications, admin
│   │   ├── core/                         # config.py, security.py
│   │   ├── database/                     # connection.py (AsyncMongoClient + fallback), migrate_json_to_mongodb.py
│   │   ├── ml/                           # sentiment_service.py, cyberbullying_service.py, text_cleaner.py, saved_models/
│   │   ├── schemas/                      # Pydantic request/response contracts
│   │   ├── services/                     # Business logic, SMTP, FCM, PDF reports, recommendation & wellbeing engines
│   │   └── main.py                       # FastAPI entrypoint (lifespan + serverless startup guard)
│   ├── tests/                            # run_tests.py, test_backend.py, test_security_admin_timezone.py, debug_step.py, test_live_sync.py
│   ├── requirements.txt                  # Lean runtime dependencies for deployment
│   ├── requirements-dev.txt              # Offline ML training & pytest dependencies
│   ├── CONFIGURATION_GUIDE.md
│   ├── FIREBASE_FCM_SETUP.md
│   └── MONGODB_SETUP.md
├── frontend/                             # React + Vite web application
│   ├── src/
│   │   ├── components/                   # Navbar, Sidebar, ProtectedRoute, PasswordInput, StatCard
│   │   ├── context/                      # AuthContext, ThemeContext
│   │   ├── layouts/                      # DashboardLayout
│   │   ├── pages/                        # 15 page views
│   │   ├── services/api.js               # Axios instance with JWT, X-Timezone & URL normalization
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── tests/wellbeingUiConsistency.test.mjs
│   ├── vercel.json                       # SPA rewrite rules for Vite routes
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── ml_models/                            # Datasets, training scripts & evaluation artifacts
│   ├── datasets/                         # generate_sentiment_data.py, generate_cyberbullying_data.py, CSV datasets
│   ├── preprocessing/text_cleaner.py
│   ├── training/                         # train_sentiment.py, train_cyberbullying.py
│   ├── saved_models/                     # Serialized .joblib classifiers & TF-IDF vectorizers
│   └── evaluation/                       # sentiment_metrics.json, cyberbullying_metrics.json
├── docs/                                 # Architecture, API, Database, ML & setup documentation
├── .gitignore
└── README.md
```

---

## 8. How the Application Works

```mermaid
sequenceDiagram
    participant U as User / Android Device
    participant App as Android App (UsageSyncWorker)
    participant API as FastAPI Backend
    participant DB as MongoDB Atlas
    participant Web as React Web Dashboard

    U->>App: Sign in / Pair with 6-digit code & grant Usage Access
    App->>App: Collect today's UsageStats + UsageEvents (local calendar day)
    App->>App: Check cached app_usage_limits -> fire local alert at 80% / 100%
    App->>API: POST /api/usage/mobile-sync + POST /api/usage/mobile/alerts
    API->>DB: Idempotent upsert (userId + deviceId + packageName + date)
    Web->>API: GET /api/analytics/dashboard & GET /api/usage/mobile/status (X-Timezone)
    API->>DB: Query deduplicated daily totals & limits
    DB-->>Web: Return live screen-time, wellbeing score & notifications
```

1. **Identity & Onboarding**: Users register on the web app, verify their email with a 6-digit OTP (`email_verification_otps`), and sign in to get a JWT bound to their current `tokenVersion`.
2. **Android Usage Synchronization**: After signing in or pairing via a temporary 6-digit code, the Android app validates `PACKAGE_USAGE_STATS` and collects foreground session totals for the device's local calendar day. Records queue in Room if offline and flush via WorkManager when connectivity returns.
3. **Limit Evaluation & Alerts**: Background monitoring compares present-day foreground usage against `app_usage_limits` (80% warning and 100% exceeded), triggering local Android notifications once per threshold/day and syncing alert events to `/api/usage/mobile/alerts` + the website Notification Center.
4. **AI & Scoring**: Users can analyze drafted/received text for sentiment and cyberbullying toxicity, compute their 5-factor wellbeing index, review personalized recommendations, chat with the Wellness Assistant, or download a PDF summary report.

---

## 9. Android Application Setup

The primary, production-aligned Android client is **`android-app/`** (`com.resilify.mobile`, minSdk `26`, targetSdk `34`, compileSdk `34`, Java `17`). A streamlined companion module also exists in `android-companion/` (`com.resilify.ai.companion`).

### Prerequisites
- Android Studio (with Android SDK Platform 34 & Build Tools)
- JDK 17
- *(Optional for remote push)* Firebase project `google-services.json` placed in `android-app/app/google-services.json` (excluded from Git via `.gitignore`). `android-app/app/build.gradle.kts` conditionally applies the Google Services Gradle plugin only when `google-services.json` is present, so local builds succeed even without Firebase configured.

### Build & Run (`android-app`)

```powershell
cd android-app

# Run JVM unit tests (includes ForegroundSessionAggregatorTest)
.\gradlew.bat testDebugUnitTest

# Build debug APK
.\gradlew.bat assembleDebug
```

Generated APK location: `android-app/app/build/outputs/apk/debug/app-debug.apk`.

### Permissions & Device Notes
- **Usage Access (`PACKAGE_USAGE_STATS`)**: Special app-op permission requiring explicit user approval in **Settings → Usage Access** (`Settings.ACTION_USAGE_ACCESS_SETTINGS`). It cannot be granted silently.
- **Notifications (`POST_NOTIFICATIONS`)**: Runtime permission requested on Android 13 (API 33) and above.
- **Background Sync**: Uses Android `WorkManager` (`PeriodicWorkRequest` minimum interval: **15 minutes**). Delivery timing is governed by Android battery/Doze policies and is therefore inexact rather than guaranteed to the exact minute.
- **API URL**: Configured inside the Android app server URL field — use `http://10.0.2.2:8000/api/` on the Android Emulator, your machine's LAN IP (`http://<LAN-IP>:8000/api/`) on a physical device on Wi-Fi, or your HTTPS backend URL for deployed instances. Note: release builds disallow `localhost` and `127.0.0.1` in `AuthRepository.setBaseUrl()`.

*(Companion module build check from repo root: `& ".\android-app\gradlew.bat" -p ".\android-companion" assembleDebug`)*

---

## 10. Frontend Setup

```powershell
cd frontend

# Install packages
npm install

# Run development server (port 3000 with /api proxy to http://localhost:8000)
npm run dev

# Build for production (outputs to frontend/dist/)
npm run build

# Run UI consistency test suite (9 tests)
npm test
```

### API Resolution Logic (`frontend/src/services/api.js`)
- If `VITE_API_URL` is set, `api.js` normalizes trailing slashes and appends `/api` automatically if omitted.
- When running locally without `VITE_API_URL`, HTTP origins resolve dynamically to `<protocol>//<hostname>:8000/api`; HTTPS origins without an explicit port default to `/api`.

---

## 11. Backend Setup

```powershell
# From repository root
cd backend

# Create & activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install runtime dependencies
pip install -r requirements.txt

# (Optional) Install offline ML training & pytest dependencies
pip install -r requirements-dev.txt

# Start FastAPI server (matches Vercel Root Directory layout)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive OpenAPI documentation is available locally at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/api/health`

---

## 12. Database Configuration

RESILIFY uses **MongoDB Atlas** (or local MongoDB) via the official PyMongo Async driver (`pymongo.AsyncMongoClient`), configured through `MONGODB_URI` and `DATABASE_NAME` (`digital_wellbeing_db` by default).

- Startup runs `ping`, verifies `is_fallback = False`, creates indexes (`ensure_indexes()` and `ensure_single_admin_index()`), and reports live status via `GET /api/health` (`"database": "mongodb"` vs `"fallback_store"`).
- In **production** (`APP_ENV=production`), startup **fails closed** if `MONGODB_URI`, `SECRET_KEY`, or database connectivity is missing/invalid; JSON fallback (`ALLOW_JSON_FALLBACK`) is strictly disallowed in production.
- See [backend/MONGODB_SETUP.md](file:///c:/Users/pulak/OneDrive/Desktop/final/backend/MONGODB_SETUP.md) for Atlas setup and [backend/app/database/migrate_json_to_mongodb.py](file:///c:/Users/pulak/OneDrive/Desktop/final/backend/app/database/migrate_json_to_mongodb.py) for non-destructive local-to-Atlas migration.

### MongoDB Collections & Indexes
| Collection | Purpose |
|---|---|
| `users` | User & single admin accounts (`email` unique index, `idx_single_admin_unique` partial index on `role="admin"`) |
| `pending_registrations` | Temporary signup payloads awaiting OTP verification (`email` unique index + 24h TTL on `expiresAtDate`) |
| `email_verification_otps` | Hashed 6-digit signup OTPs (`email + used` lookup + 5m TTL on `expiresAtDate`) |
| `password_reset_otps` | Hashed recovery OTPs & single-use reset tokens (`email + used` lookup + TTL on `expiresAtDate`) |
| `otp_rate_limits` | Persistent resend cooldown state (`email + purpose` + TTL on `expiresAtDate`) |
| `usage_records` | Manual and Android usage records (idempotent lookup on `userId + deviceId + packageName + date`) |
| `mobile_devices` | Paired Android devices (`userId + deviceId` unique index) |
| `app_usage_limits` | Per-user daily app limits (`userId + packageName`) |
| `usage_alert_events` | Deduplicated 80% warning & 100% limit-exceeded alert events |
| `sentiment_analyses` | Consent-stored sentiment predictions (`userId + createdAt`) |
| `cyberbullying_analyses` | Consent-stored toxicity classifications (`userId + createdAt`) |
| `wellbeing_scores` | Daily computed wellbeing index & self-report check-in inputs |
| `recommendations` | Generated behavioral interventions & completion state |
| `privacy_settings` | User consent toggles (`userId` index) |
| `notifications` & `fcm_tokens` | Website notification center entries & registered Android device push tokens |
| `admin_audit_logs` | Immutable record of administrative status changes and CSV/PDF report exports |

---

## 13. Environment Variables Configuration

Configure these variable **names** inside `backend/.env` for local development or inside your hosting provider's Environment Variables panel (never commit `.env` or secret values to Git). Full details are in [backend/CONFIGURATION_GUIDE.md](file:///c:/Users/pulak/OneDrive/Desktop/final/backend/CONFIGURATION_GUIDE.md).

### Backend Variable Names (`backend/.env` / Vercel Backend)
| Category | Variable Names | Notes |
|---|---|---|
| **Runtime & CORS** | `APP_ENV`, `SECRET_KEY`, `ALLOW_JSON_FALLBACK`, `FRONTEND_URL`, `CORS_ORIGINS` (or `ALLOWED_ORIGINS`) | Set `APP_ENV=production`, `ALLOW_JSON_FALLBACK=false`, and a 24+ char `SECRET_KEY` in production |
| **MongoDB** | `MONGODB_URI`, `DATABASE_NAME` | `DATABASE_NAME` defaults to `digital_wellbeing_db` |
| **Admin Bootstrap** | `ADMIN_BOOTSTRAP_NAME`, `ADMIN_BOOTSTRAP_EMAIL`, `ADMIN_BOOTSTRAP_PASSWORD` | Controls the single allowed administrator account; dev demo admin is auto-disabled whenever `APP_ENV=production` or valid bootstrap env vars exist |
| **Email OTP (SMTP)** | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` (or `SMTP_EMAIL`), `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_FROM_NAME`, `SMTP_USE_TLS`, `SMTP_USE_SSL` | Required for registration OTP & password reset OTP; missing config fails explicitly with HTTP `503` |
| **OTP Policy (Optional)** | `OTP_EXPIRY_MINUTES`, `OTP_RESEND_COOLDOWN_SECONDS`, `OTP_MAX_ATTEMPTS` | Defaults: `5` min expiry, `60`s cooldown, `5` attempts |
| **Gemini AI (Optional)** | `GEMINI_API_KEY`, `GEMINI_MODEL` | Defaults to `gemini-2.5-flash`; falls back cleanly to rule engine if unavailable |
| **Firebase FCM (Optional)** | `FIREBASE_SERVICE_ACCOUNT_JSON`, `FIREBASE_CREDENTIALS_PATH`, `FIREBASE_PROJECT_ID` | Needed only for remote Android push delivery; see [backend/FIREBASE_FCM_SETUP.md](file:///c:/Users/pulak/OneDrive/Desktop/final/backend/FIREBASE_FCM_SETUP.md) |

### Frontend Variable Names (`frontend/.env` / Vercel Frontend)
| Variable Name | Purpose |
|---|---|
| `VITE_API_URL` | Public URL of the deployed backend API (e.g., `https://<backend-domain>.vercel.app/api`) |

---

## 14. Machine Learning Components

Both NLP models are built with `scikit-learn` (`FeatureUnion` TF-IDF word/character n-grams + `LogisticRegression` with negation-preserving preprocessing in `text_cleaner.py`) and bundled inside `backend/app/ml/saved_models/` so serverless deployments require no external training directory. Model artifacts are verified at startup for feature dimension compatibility and return HTTP `503` if missing (no fabricated fallback predictions).

Measured evaluation metrics recorded in `ml_models/evaluation/`:

| Classifier | Classes | Train / Test Unique Samples | Stratified 5-Fold Macro F1 | Holdout Accuracy | Holdout Macro F1 | Independent Unseen Set Accuracy |
|---|---|---|---|---|---|---|
| **Sentiment Analysis** (`sentiment_metrics.json`) | `negative`, `neutral`, `positive` | `240` / `60` (`300` total) | `0.8215` | `78.33%` | `0.7766` | `100.0%` (`15/15`) |
| **Cyberbullying Shield** (`cyberbullying_metrics.json`) | `Non-bullying`, `Insulting language`, `Harassment`, `Threatening language`, `Hate-related language` | `238` / `60` (`298` total) | `0.8298` | `76.67%` | `0.7667` | `93.33%` (`14/15`) |

To retrain models locally (requires `pip install -r backend/requirements-dev.txt`):

```powershell
# Run from repository root
python ml_models/training/train_sentiment.py
python ml_models/training/train_cyberbullying.py
```

---

## 15. API Documentation

Base prefix: `/api` (full interactive schema at `/docs` when the backend runs).

| Group | Endpoints | Description |
|---|---|---|
| **System** | `GET /`, `GET /api/health` | Service metadata, live DB vs fallback status, Gemini readiness & ML model load status |
| **Auth & Privacy** | `POST /api/auth/register` (`.../send-otp`), `POST /api/auth/register/resend-otp`, `POST /api/auth/register/verify-otp`, `POST /api/auth/login`, `GET /api/auth/me`, `PUT /api/auth/profile`, `GET /api/auth/privacy`, `PUT /api/auth/privacy`, `POST /api/auth/forgot-password`, `POST /api/auth/forgot-password/verify-otp`, `POST /api/auth/reset-password`, `GET /api/auth/login-options`, `GET /api/auth/email-status`, `DELETE /api/auth/delete-account` | OTP registration, JWT auth, profile/location updates, persisted privacy settings, OTP password reset, account erasure |
| **Usage, Limits & Android Sync** | `POST /api/usage`, `GET /api/usage`, `GET /api/usage/summary`, `DELETE /api/usage/{record_id}`, `POST /api/usage/mobile/sync` (`/mobile-sync`), `GET /api/usage/mobile/status` (`/device-status`), `GET /api/usage/daily`, `GET /api/usage/app-breakdown`, `GET /api/usage/mobile/history` (`/history`), `GET /api/usage/mobile/devices`, `POST /api/usage/mobile/devices/register` (`/device-register`), `DELETE /api/usage/mobile/devices/{device_id}` (`/device-disconnect`), `DELETE /api/usage/mobile-data`, `POST /api/usage/pairing-code/generate`, `POST /api/usage/pair-device`, `GET /api/usage/limits`, `POST /api/usage/limits`, `PUT /api/usage/limits/{limit_id}`, `DELETE /api/usage/limits/{limit_id}`, `POST /api/usage/mobile/alerts`, `GET /api/usage/mobile/alerts` | Idempotent Android usage upsert, device pairing, per-app limits, threshold alerts & privacy deletion |
| **AI & NLP** | `POST /api/ai/sentiment/analyze`, `GET /api/ai/sentiment/history`, `POST /api/ai/cyberbullying/analyze`, `GET /api/ai/cyberbullying/history` | Verified NLP inference & consent-gated user history |
| **Wellbeing, Recs, Analytics & Assistant** | `GET /api/wellbeing/score`, `POST /api/wellbeing/recalculate`, `GET /api/wellbeing/history`, `GET /api/recommendations`, `POST /api/recommendations/generate`, `PATCH /api/recommendations/{rec_id}/toggle`, `GET /api/analytics/dashboard`, `GET /api/analytics/weekly`, `GET /api/analytics/monthly`, `GET /api/analytics/reports`, `GET /api/analytics/export-pdf`, `POST /api/assistant/chat`, `GET /api/assistant/status` | 5-factor wellbeing index, persisted recommendations, reports, PDF export & assistant |
| **Notifications** | `POST /api/notifications/fcm/register`, `POST`/`DELETE /api/notifications/fcm/unregister`, `GET /api/notifications/diagnostics`, `GET /api/notifications`, `PATCH /api/notifications/{notif_id}/read`, `PATCH /api/notifications/read-all`, `POST /api/notifications/test`, `POST /api/notifications/admin/send` | Unified web + FCM notification delivery & read states |
| **Administrator (`role == "admin"`)** | `GET /api/admin/dashboard`, `GET /api/admin/users`, `GET /api/admin/users/{user_id}`, `GET /api/admin/users/{user_id}/usage`, `GET /api/admin/users/{user_id}/devices`, `GET /api/admin/users/{user_id}/analytics`, `PATCH /api/admin/users/{user_id}/status`, `GET /api/admin/reports/daily`, `GET /api/admin/reports/daily/export`, `GET /api/admin/analytics`, `GET /api/admin/audit-logs` | User oversight, CSV/PDF daily exports, platform analytics & audit logs |

---

## 16. Authentication and Security

- **Password Hashing**: PBKDF2-HMAC-SHA256 with `150,000` iterations and unique 16-byte random cryptographic salts (`bcrypt` legacy compatibility included).
- **OTP Security**: Cryptographically random 6-digit codes stored only as HMAC-SHA256 salted digests (`hash_otp`), bound to normalized email and purpose, with 5-minute expiry, 5 max attempts, 60-second persisted cooldown (`otp_rate_limits`), rollback if SMTP fails, and non-enumerating password-reset responses.
- **JWT Session Revocation**: Password changes and role demotions increment `tokenVersion`, immediately invalidating previously issued tokens.
- **Single Fixed Administrator**: Enforced via `idx_single_admin_unique` partial unique MongoDB index, runtime demotion of unauthorized admins, blocked profile/password edits and self-deletion on `/api/auth/profile` & `/api/auth/delete-account`, and server-side verification against the configured admin email.
- **Privacy Guarantee**: Administrators never receive access to user private message drafts submitted to sentiment/cyberbullying analyzers.

---

## 17. Notification System

RESILIFY combines three transparent notification layers:
1. **Local Android Limit Alerts (`AppLimitMonitor` + `NotificationHelper`)**: Evaluates today's foreground usage against cached Room app limits during `UsageSyncWorker` runs and fires native Android shade notifications at **80% warning** and **100% limit exceeded**, deduplicated once per threshold/app/user/device/local-day.
2. **Website Notification Center (`Navbar.jsx`)**: Polls `/api/notifications` when visible and supports per-item read and mark-all-read actions.
3. **Remote FCM Push (`notification_service.py` + `ResilifyFirebaseMessagingService`)**: Dispatches via Firebase Admin SDK or HTTP v1 REST API when Firebase credentials + device FCM tokens are configured, deactivating stale unregistered tokens automatically. When Firebase server credentials are absent, diagnostics (`GET /api/notifications/diagnostics`) report the exact missing configuration without faking delivery.

---

## 18. Screen-Time Monitoring and Analytics

- **Canonical Daily Calculation**: `UsageStatsHelper` + `ForegroundSessionAggregator` track exact foreground durations in **seconds** using the device's local calendar-day midnight boundary and IANA `timezone`, excluding RESILIFY's own package while preserving sub-minute apps.
- **Idempotent Cloud Sync**: `POST /api/usage/mobile/sync` upserts by `(userId, deviceId, packageName, date)` without double-counting repeated WorkManager syncs; disconnecting a device preserves historical usage records.
- **Deterministic Digital Wellbeing Formula**:

```text
Overall Score = round(
    0.30 * ScreenTimeControl
  + 0.20 * UsageConsistency
  + 0.20 * GoalAchievement
  + 0.15 * BreakFrequency
  + 0.15 * EmotionalBalance
)   [clamped to 10..100]
```

*Categories*: `85–100` Excellent · `70–84` Good · `50–69` Moderate · `35–49` Needs Attention · `< 35` Critical. Strictly non-diagnostic educational/behavioral awareness.

---

## 19. Admin Dashboard

Accessible via `/admin/login` and `/admin` exclusively by the single server-configured administrator:
- Live KPI cards (registered users, verified vs pending OTP accounts, active/inactive users, connected/disconnected devices, today's total screen time, notification/sync error counters).
- Searchable, paginated User Directory filtering by name, email, phone number, **Location**, role, verification status, account status, and registration date range.
- Per-user drill-down inspection modal (devices, custom date-range usage charts, limits & alerts, wellbeing & anonymized AI counts).
- All-User Daily Reports table with **CSV** and pure-Python **PDF** export.
- Multi-day Platform Analytics charts (DAU, registrations, screen-time trend, top apps, FCM delivery stats), broadcast notification sender, and Admin Audit Log viewer.

---

## 20. Deployment Instructions (Vercel)

RESILIFY is structured for two separate Vercel projects from this single repository:

### Backend Project on Vercel
1. Import repository `jayram333/Resilify` in Vercel.
2. **Framework Preset**: `FastAPI`
3. **Root Directory**: `backend`
4. **Install Command**: `pip install -r requirements.txt` (entry point `app/main.py` is auto-detected; do **not** add legacy `builds` config).
5. Add all production backend environment variable names listed in [Section 13](#13-environment-variables-configuration) (`APP_ENV=production`, `ALLOW_JSON_FALLBACK=false`, `MONGODB_URI`, `SECRET_KEY`, `FRONTEND_URL`, `ADMIN_BOOTSTRAP_*`, `SMTP_*`, etc.) and ensure MongoDB Atlas Network Access permits Vercel connections.

### Frontend Project on Vercel
1. Import repository `jayram333/Resilify` as a second Vercel project.
2. **Framework Preset**: `Vite`
3. **Root Directory**: `frontend` (includes [frontend/vercel.json](file:///c:/Users/pulak/OneDrive/Desktop/final/frontend/vercel.json) SPA rewrite so direct/refreshed routes work).
4. **Build Command**: `npm run build` · **Output Directory**: `dist`
5. Set `VITE_API_URL` to your deployed backend URL (e.g., `https://<your-backend>.vercel.app/api`).
6. Set `FRONTEND_URL` on the Backend Vercel project to your live frontend URL and redeploy backend if needed.

---

## 21. How to Run the Complete Project

### Local Run (2 Terminals)

**Terminal 1 — Backend (run from `backend/`):**
```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — Frontend (run from `frontend/`):**
```powershell
cd frontend
npm run dev
```

Open `http://localhost:3000` in your browser and `http://localhost:8000/docs` for Swagger API docs.

### Automated Verification Suites

```powershell
# Backend comprehensive security, OTP, RBAC, ML, timezone & persistence suite
python -u backend/tests/test_security_admin_timezone.py

# Backend 25-test API, ML & Android sync integration suite
python -u backend/tests/run_tests.py

# Pytest suite (requires pytest installed via backend/requirements-dev.txt)
python -m pytest backend/tests/test_backend.py -v

# Frontend production build & UI consistency tests
npm --prefix frontend run build
npm --prefix frontend test

# Android unit tests & debug APKs
Push-Location android-app; .\gradlew.bat testDebugUnitTest assembleDebug; Pop-Location
& ".\android-app\gradlew.bat" -p ".\android-companion" assembleDebug
```

---

## 22. Screenshots

No static UI screenshots are stored in this repository yet. After running the frontend (`npm run dev`), web views are rendered live across all routes (`/`, `/login`, `/admin/login`, `/register`, `/dashboard`, `/usage`, `/sentiment`, `/cyberbullying`, `/wellbeing`, `/recommendations`, `/analytics`, `/assistant`, `/profile`, `/privacy`, `/admin`).

---

## 23. Future Enhancements

- Capture and add verified dashboard/mobile screenshots to `docs/screenshots/`.
- Add GitHub Actions CI workflows running backend tests, `npm run build`, and Android Gradle checks on pull requests.
- Add multi-language NLP dataset expansion for regional social media slang and transliterated text.
- Package Play Store release signing configuration externally via CI secrets rather than debug builds.

---

## 24. Contributing

1. Fork or branch from `main` (keep `.env`, `local.properties`, `google-services.json`, keystores, and local `backend/app/database/storage/*.json` files untracked).
2. Make focused changes following existing frontend (`frontend/src`), FastAPI (`backend/app`), or Android (`android-app/`) conventions.
3. Run the backend tests, `npm --prefix frontend run build`, `npm --prefix frontend test`, and Android Gradle checks before opening a pull request.

---

## 25. License

This project is for Educational purpose.

👤 Author JAY RAM

B.Tech – Information Technology | Frontend Developer | Backend Learner | Github:- https://github.com/jayram333

⭐ If you like this project, don't forget to Star the repository.
