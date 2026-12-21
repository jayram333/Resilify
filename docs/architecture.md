# System Architecture Documentation
## AI-Powered Student Digital Wellbeing and Social Media Resilience Assistant
**Degree:** Bachelor of Technology in Information Technology (Final Year Project)

---

### 1. High-Level System Architecture

The application adopts a decoupled, multi-tier client-server micro-monolith architecture designed for scalability, low latency, and zero invasive surveillance.

```mermaid
flowchart TD
    subgraph ClientTier ["Presentation Tier (React 18 + Vite + Tailwind CSS)"]
        SPA["Single Page Application (SPA)"]
        AuthCtx["Auth Context & JWT Bearer Storage"]
        Router["React Router v6 Protected Guard"]
        VViews["15 Modular SaaS Views"]
        Charts["Recharts Visualizations & PDF Exporter"]
    end

    subgraph APITier ["Application & API Tier (FastAPI Python 3.11)"]
        Uvicorn["ASGI Server (Uvicorn)"]
        RouterAPI["REST API Endpoints (/api/v1)"]
        JWTMw["JWT Authentication & RBAC Middleware"]
        CORS["CORS Handler"]
    end

    subgraph ServiceTier ["Business Logic & Intelligence Engines"]
        UsageEngine["Screen-Time & Consumption Engine"]
        ScoringEngine["5-Factor Deterministic Wellbeing Engine"]
        RecEngine["Personalized Intervention Engine"]
        WellnessAssistant["Conversational Wellness Assistant"]
        PDFGen["ReportLab PDF Generator"]
    end

    subgraph MLTier ["AI & NLP Processing Pipeline"]
        Cleaner["Text Normalization & Regex Cleaner"]
        Vectorizer["TF-IDF Vectorizers (N-gram sublinear)"]
        SentimentModel["Trinomial Sentiment Classifier (LogReg)"]
        BullyingModel["5-Class Cyberbullying Classifier (LogReg)"]
    end

    subgraph PersistenceTier ["Database & Storage Tier"]
        MongoDB[("MongoDB 9.0 / Atlas Cloud")]
        FallbackStore[("High-Resilience JSON Store (Auto-Fallback)")]
        ModelStore[("Saved Joblib Models & Vectorizers")]
    end

    SPA --> AuthCtx
    AuthCtx --> Router
    Router --> VViews
    VViews --> Charts
    VViews -->|HTTP / JSON via Axios| Uvicorn
    Uvicorn --> RouterAPI
    RouterAPI --> JWTMw
    JWTMw --> ServiceTier
    ServiceTier --> MLTier
    MLTier --> ModelStore
    ServiceTier --> MongoDB
    MongoDB -.-> FallbackStore
```

---

### 2. Tier Details

#### A. Presentation Tier (Frontend)
- **Framework:** React 18 with Vite build tool.
- **Styling:** Tailwind CSS with responsive breakpoints and Dark/Light mode theme switching.
- **Navigation:** React Router DOM v6 with route guard protection separating unauthenticated, authenticated student, and administrator views.
- **Visualization:** Recharts SVG charting library rendering AreaCharts, BarCharts, and PieCharts.
- **Iconography:** Lucide-React.
- **HTTP Client:** Axios with request interceptors attaching Bearer JWT tokens and global response error interception.

#### B. API Tier (Backend)
- **Framework:** FastAPI running on Uvicorn ASGI server.
- **Validation:** Pydantic v2 schemas providing automatic data validation, serialization, and OpenAPI / Swagger interactive documentation at `/docs`.
- **Security:** PBKDF2 with SHA-256 password hashing and Jose HMAC-SHA256 JWT tokens.
- **Role-Based Access Control (RBAC):** Distinct permissions separating `student` accounts from `admin` accounts. Student messages and drafts are strictly isolated.

#### C. AI & Machine Learning Tier
- **Natural Language Preprocessing:** Lowercasing, URL removal, mention stripping, emoji handling, and punctuation normalization.
- **Vectorization:** TF-IDF with sublinear term-frequency scaling and n-gram ranges (1-2 for sentiment, 1-3 for cyberbullying).
- **Classification Models:** Trained scikit-learn multi-class logistic regression models with balanced class weights.
- **Model Storage:** Serialized `.joblib` pipelines loaded into memory on server startup for sub-millisecond inference latency.

#### D. Database Tier
- **Primary:** MongoDB (local daemon or MongoDB Atlas cloud connection string).
- **Driver:** Motor (AsyncIOMotorClient) for non-blocking asynchronous database operations.
- **High-Resilience Fallback:** Automated file-persisted JSON driver activating whenever MongoDB daemon is offline, guaranteeing seamless zero-config execution for project evaluators.
