# Resilify AI &bull; Student Digital Wellbeing and Social Media Resilience Assistant

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2018%20+%20Vite-61DAFB.svg?logo=react&logoColor=black)](https://reactjs.org)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind%20CSS-38B2AC.svg?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![MongoDB](https://img.shields.io/badge/Database-MongoDB%20%2F%20Fallback-47A248.svg?logo=mongodb&logoColor=white)](https://mongodb.com)
[![Academic Project](https://img.shields.io/badge/Degree-B.Tech%20Information%20Technology-4F46E5.svg)](#)

> **Final-Year Academic Project in Information Technology (B.Tech IT)**  
> A complete, functional, production-style web application combining Artificial Intelligence, Natural Language Processing, and Full-Stack Web Development to empower university students with digital habit awareness, cyberbullying resilience, transparent wellbeing scoring, and behavioral interventions.

---

## 🌟 Key Application Features

### 1. 15 Modern SaaS Dashboard Views
1. **Landing Page (`/`):** Hero presentation, academic research badges, feature grid, and demo links.
2. **Student Registration (`/register`):** Student enrollment with voluntary data consent agreements.
3. **Login Portal (`/login`):** Unified authentication with 1-click evaluator quick-fill buttons.
4. **Forgot Password (`/forgot-password`):** Recovery workflow for university email accounts.
5. **Student Dashboard (`/dashboard`):** Real-time KPIs, Recharts weekly progress, platform distribution, and recent activity.
6. **Digital Usage Tracker (`/usage`):** Daily screen-time logger with threshold alerts and usage history.
7. **AI Sentiment Analysis (`/sentiment`):** NLP polarity analyzer (positive, neutral, negative) with confidence scores and actionable suggestions.
8. **Cyberbullying Shield (`/cyberbullying`):** 5-class NLP classifier detecting insults, harassment, threats, and hate speech with safe de-escalation protocols and hotline references.
9. **Digital Wellbeing Score (`/wellbeing`):** Transparent 5-factor mathematical index (0–100) with interactive daily habit self-checks.
10. **AI Recommendations (`/recommendations`):** Dynamic behavioral interventions categorized by focus, sleep, screen time, and cyber safety.
11. **Analytics & Reports (`/analytics`):** Longitudinal trends, date range filters, and **one-click ReportLab PDF export**.
12. **Digital Wellness Assistant (`/assistant`):** Interactive conversational resilience assistant with optometrist 20-20-20 rules and exam burnout strategies.
13. **User Profile (`/profile`):** Management of academic affiliation, password changes, and personal daily screen-time limits.
14. **Privacy Settings (`/privacy`):** Transparency center with consent toggles and one-click GDPR account & record erasure.
15. **Admin Dashboard (`/admin`):** Institutional analytics, model evaluation metrics, and user management with strict privacy isolation (zero message eavesdropping).

---

## 🛠️ Technology Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React, Recharts, Axios, React Router DOM v6.
- **Android Companion App:** Kotlin, Android Jetpack, UsageStatsManager, UsageEvents, WorkManager (15-min periodic sync), Retrofit 2, Material Design 3.
- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic v2, Python-Jose (JWT), Passlib / PBKDF2, ReportLab (PDFs).
- **Machine Learning & NLP:** Scikit-Learn, Pandas, NumPy, NLTK, Joblib.
  - TF-IDF Vectorization with sublinear term-frequency scaling and n-grams.
  - Multi-class Logistic Regression with class-weight balancing.
- **Database Layer:** MongoDB Atlas with Official PyMongo Async API (`AsyncMongoClient`) + Automated resilient local JSON store for development fallback.

---

## 🚀 Quick-Start Guide

### Prerequisites
- Python 3.11+
- Node.js v18+ & npm

---

### Step 1: Start the Backend Server

```powershell
# Navigate to the workspace root
cd c:\Users\pulak\OneDrive\Desktop\final

# Install backend dependencies (if not already installed)
pip install -r backend\requirements.txt

# Start FastAPI Uvicorn Server on port 8000
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **API Server:** `http://localhost:8000`
- **Interactive Swagger Documentation:** `http://localhost:8000/docs`

---

### Step 2: Start the Frontend Application

Open a second terminal window:

```powershell
# Navigate to frontend folder
cd c:\Users\pulak\OneDrive\Desktop\final\frontend

# Install dependencies (if needed)
npm install

# Start Vite Development Server
npm run dev
```
- **Web App URL:** `http://localhost:3000` (or `http://localhost:5173`)

### Step 3: Android Companion Application (Optional / Mobile Sync)

```powershell
# Open Android project in Android Studio or build with Gradle:
cd c:\Users\pulak\OneDrive\Desktop\final\android-companion

# Build debug APK
.\gradlew assembleDebug
```
- Launch on Android Emulator or physical device.
- Point Server URL to `http://10.0.2.2:8000/api/` (Android Emulator) or your LAN IP.
- Sign in with your Resilify account (`student@university.edu`).
- Grant **Usage Access** permission in Android Settings.
- Periodic 15-minute background sync automatically uploads screen-time metrics and verifies per-app limits.

---

For academic evaluator convenience, the system automatically initializes default accounts:

| Role | Email | Password | Access Level |
|---|---|---|---|
| **Student** | `student@university.edu` | `Student@123` | Full student dashboard, usage logger, AI scans, wellbeing score, assistant |
| **Administrator** | `admin@university.edu` | `Admin@123` | Admin control center, institutional metrics, ML health diagnostics |

*Note: The login page includes 1-click **"Demo Student"** and **"Demo Admin"** buttons to auto-populate credentials instantly.*

---

## 🧪 Automated Testing

Run the full end-to-end integration test suite verifying all 11 API endpoints, database operations, and ML models:

```powershell
# Run the automated backend test runner
python backend\tests\run_tests.py
```

### Verification Highlights:
- ✅ Health check & ML model status verified.
- ✅ Student registration & JWT bearer authorization verified.
- ✅ Sentiment analysis NLP classification verified.
- ✅ Cyberbullying 5-class detection verified.
- ✅ Screen-time logging & summary aggregation verified.
- ✅ 5-Factor mathematical wellbeing scoring verified.
- ✅ Personalized recommendation synthesis verified.
- ✅ Conversational assistant knowledge retrieval verified.
- ✅ ReportLab binary PDF generation verified.
- ✅ Role-based admin access control verified.

---

## 🤖 Retraining Machine Learning Models

The project includes training pipelines with curated datasets in `ml_models/`:

```powershell
# Retrain sentiment model
python ml_models\training\train_sentiment.py

# Retrain cyberbullying multi-class classifier
python ml_models\training\train_cyberbullying.py
```
Trained `.joblib` model binaries and `.json` evaluation reports are saved in `ml_models/saved_models/` and `ml_models/evaluation/`.

---

## 📐 Scoring Formula Specification

The Digital Wellbeing Score ($S \in [0, 100]$) is computed deterministically:

$$S = 0.30 \cdot C_{\text{screen}} + 0.20 \cdot C_{\text{consistency}} + 0.20 \cdot C_{\text{goal}} + 0.15 \cdot C_{\text{breaks}} + 0.15 \cdot C_{\text{valence}}$$

- **Score Categories:**
  - **85 – 100:** Excellent
  - **70 – 84:** Good
  - **50 – 69:** Moderate
  - **35 – 49:** Needs Attention
  - **0 – 34:** Critical

*Ethical Disclaimer: The wellbeing score is an indicative behavioral awareness metric, not a clinical psychiatric diagnosis.*

---

## 🌐 Production Deployment Guide

### Frontend (Vercel / Netlify)
1. Build the frontend: `cd frontend && npm run build`.
2. Connect repository to Vercel/Netlify.
3. Set environment variable: `VITE_API_URL=https://your-backend-api.onrender.com/api`.
4. Output directory: `dist`.

### Backend (Render / Railway)
1. Build command: `pip install -r backend/requirements.txt`.
2. Start command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`.
3. Set environment variables:
   - `SECRET_KEY`: High-entropy random string.
   - `MONGODB_URI`: MongoDB Atlas connection string (`mongodb+srv://...`).
   - `GEMINI_API_KEY`: (Optional) Google Gemini API key for external LLM generation.

---

## 📂 Project Directory Structure

```
final/
├── frontend/                     # React 18 + Vite + Tailwind CSS Single Page App
│   ├── src/
│   │   ├── components/           # Reusable UI (Navbar, Sidebar, StatCard, ProtectedRoute)
│   │   ├── context/              # AuthContext, ThemeContext
│   │   ├── layouts/              # DashboardLayout
│   │   ├── pages/                # All 15 functional application views
│   │   ├── services/             # Axios API client with JWT interceptors
│   │   ├── App.jsx               # Client routes & guards
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── backend/                      # FastAPI Python Application
│   ├── app/
│   │   ├── api/                  # Auth, Usage, AI, Wellbeing, Recs, Analytics, Assistant, Admin
│   │   ├── core/                 # Config & Security (PBKDF2, JWT)
│   │   ├── database/             # PyMongo Async MongoDB connection & resilient fallback engine
│   │   ├── ml/                   # Sentiment & Cyberbullying service wrappers
│   │   ├── models/ & schemas/    # Pydantic v2 data models
│   │   ├── services/             # Core business logic & ReportLab PDF exporter
│   │   └── main.py               # FastAPI entrypoint, lifespan, CORS
│   ├── tests/                    # Automated integration test runner
│   └── requirements.txt
├── ml_models/                    # Machine Learning Pipeline
│   ├── datasets/                 # Curated sentiment & cyberbullying datasets
│   ├── preprocessing/            # NLP text normalization cleaner
│   ├── training/                 # Model training & evaluation scripts
│   ├── saved_models/             # Exported .joblib models & TF-IDF vectorizers
│   └── evaluation/               # Metrics, classification reports, confusion matrices
├── docs/                         # B.Tech Academic Project Documentation
│   ├── architecture.md           # Mermaid system diagrams & tier descriptions
│   ├── database_design.md        # Document schemas, ER diagram & privacy policies
│   ├── api_documentation.md      # Detailed REST endpoint reference
│   ├── ml_methodology.md         # NLP methodology, dataset sources & metrics
│   └── final_year_project_report.md # Comprehensive 20-section academic thesis
├── .gitignore
└── README.md
```
