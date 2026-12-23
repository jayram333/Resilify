import os
import sys
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pydantic import ConfigDict
from pydantic_settings import BaseSettings

# Resolve backend/ and backend/.env reliably regardless of current working directory
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
ENV_FILE_PATH = BACKEND_DIR / ".env"
if ENV_FILE_PATH.exists():
    load_dotenv(dotenv_path=ENV_FILE_PATH, override=False)

DEFAULT_DEV_SECRET = "resilify-btech-secret-key-2026-wellbeing-secure-token"
PLACEHOLDER_MARKERS = (
    "YOUR_USERNAME",
    "YOUR_PASSWORD",
    "YOUR_CLUSTER",
    "YOUR_SECURE_RANDOM_SECRET",
    "YOUR_GEMINI_API_KEY",
    "MY_ADMIN_EMAIL",
    "MY_ADMIN_PASSWORD",
    "YOUR_ADMIN_EMAIL",
    "YOUR_ADMIN_PASSWORD",
)


def _parse_bool(val: str, default: bool = False) -> bool:
    if val is None:
        return default
    return str(val).strip().lower() in ("true", "1", "yes", "on")


def _parse_cors_origins(app_env: str, frontend_url: str = "") -> List[str]:
    raw = os.getenv("CORS_ORIGINS", "") or os.getenv("ALLOWED_ORIGINS", "")
    origins: List[str] = []
    if raw.strip():
        origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    else:
        origins = [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]
        if app_env != "production":
            origins.append("*")

    cleaned_frontend = (frontend_url or "").strip().rstrip("/")
    if cleaned_frontend and not is_placeholder_value(cleaned_frontend) and "*" not in origins:
        if cleaned_frontend not in origins:
            origins.append(cleaned_frontend)
    return origins


def is_placeholder_value(val: str) -> bool:
    if not val or not str(val).strip():
        return True
    upper_val = str(val).upper()
    return any(marker in upper_val for marker in PLACEHOLDER_MARKERS)


class Settings(BaseSettings):
    model_config = ConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "Resilify - Behavioral Telemetry & Digital Wellbeing Assistant"
    API_V1_STR: str = "/api"
    APP_ENV: str = os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower()

    # Security & JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", DEFAULT_DEV_SECRET)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 24 * 7)))

    # MongoDB Atlas / Local MongoDB Configuration
    MONGODB_URI: str = os.getenv("MONGODB_URI", "")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "digital_wellbeing_db")
    ALLOW_JSON_FALLBACK: bool = _parse_bool(
        os.getenv("ALLOW_JSON_FALLBACK"),
        default=(os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower() != "production"),
    )

    # SMTP / Email OTP Delivery Configuration
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "") or os.getenv("SMTP_EMAIL", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "") or (os.getenv("SMTP_USER", "") or os.getenv("SMTP_EMAIL", ""))
    SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "Resilify Security")
    SMTP_USE_TLS: bool = _parse_bool(os.getenv("SMTP_USE_TLS"), default=True)
    SMTP_USE_SSL: bool = _parse_bool(os.getenv("SMTP_USE_SSL"), default=False)
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173").strip().rstrip("/")

    # OTP Security Policies
    OTP_EXPIRY_MINUTES: int = int(os.getenv("OTP_EXPIRY_MINUTES", "5"))
    OTP_RESEND_COOLDOWN_SECONDS: int = int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))
    OTP_MAX_ATTEMPTS: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))

    # Trusted Development Demo Seeding & Server-Side Admin Bootstrap
    SEED_DEMO_USERS: bool = _parse_bool(
        os.getenv("SEED_DEMO_USERS"),
        default=(os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower() != "production"),
    )
    ENABLE_DEV_DEMO_ADMIN: bool = _parse_bool(
        os.getenv("ENABLE_DEV_DEMO_ADMIN"),
        default=(os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower() != "production"),
    )
    DEV_DEMO_ADMIN_NAME: str = os.getenv("DEV_DEMO_ADMIN_NAME", "System Administrator (Demo)")
    DEV_DEMO_ADMIN_EMAIL: str = os.getenv("DEV_DEMO_ADMIN_EMAIL", "23l31a12d7@gmail.com")
    DEV_DEMO_ADMIN_PASSWORD: str = os.getenv("DEV_DEMO_ADMIN_PASSWORD", "Admin@333")
    ADMIN_BOOTSTRAP_NAME: str = os.getenv("ADMIN_BOOTSTRAP_NAME", "System Administrator")
    ADMIN_BOOTSTRAP_EMAIL: str = os.getenv("ADMIN_BOOTSTRAP_EMAIL", "")
    ADMIN_BOOTSTRAP_PASSWORD: str = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "")

    # LLM Integration (GEMINI_API_KEY)
    LLM_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Firebase Cloud Messaging (FCM) Configuration (never commit service account keys)
    FIREBASE_CREDENTIALS_PATH: str = os.getenv("FIREBASE_CREDENTIALS_PATH", "")
    FIREBASE_SERVICE_ACCOUNT_JSON: str = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "")
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "")

    # CORS
    CORS_ORIGINS: List[str] = _parse_cors_origins(
        os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower(),
        os.getenv("FRONTEND_URL", ""),
    )

    def get_configured_admin_email(self) -> str:
        email = (self.ADMIN_BOOTSTRAP_EMAIL or "").strip().lower()
        if not email or is_placeholder_value(email):
            return ""
        return email

    def has_valid_admin_bootstrap(self) -> bool:
        email = self.get_configured_admin_email()
        pwd = (self.ADMIN_BOOTSTRAP_PASSWORD or "").strip()
        return bool(email and pwd and not is_placeholder_value(pwd) and "@" in email)

    def is_dev_demo_admin_allowed(self) -> bool:
        env_name = (self.APP_ENV or "development").strip().lower()
        return env_name != "production" and bool(self.ENABLE_DEV_DEMO_ADMIN) and bool(self.SEED_DEMO_USERS)

    def is_dev_demo_admin_active(self) -> bool:
        if not self.is_dev_demo_admin_allowed():
            return False
        # Never override an explicitly configured backend/.env administrator
        if self.has_valid_admin_bootstrap():
            return False
        email = (self.DEV_DEMO_ADMIN_EMAIL or "").strip().lower()
        pwd = (self.DEV_DEMO_ADMIN_PASSWORD or "").strip()
        return bool(email and pwd and "@" in email)

    def get_effective_admin_config(self) -> tuple[str, str, str] | None:
        if self.has_valid_admin_bootstrap():
            boot_email = self.get_configured_admin_email()
            boot_pass = (self.ADMIN_BOOTSTRAP_PASSWORD or "").strip()
            boot_name = (self.ADMIN_BOOTSTRAP_NAME or "System Administrator").strip() or "System Administrator"
            return boot_email, boot_pass, boot_name
        if self.is_dev_demo_admin_active():
            demo_email = (self.DEV_DEMO_ADMIN_EMAIL or "").strip().lower()
            demo_pass = (self.DEV_DEMO_ADMIN_PASSWORD or "").strip()
            demo_name = (self.DEV_DEMO_ADMIN_NAME or "System Administrator (Demo)").strip() or "System Administrator (Demo)"
            return demo_email, demo_pass, demo_name
        return None

    def get_effective_admin_email(self) -> str:
        cfg = self.get_effective_admin_config()
        return cfg[0] if cfg else ""

    def validate_runtime_security(self) -> None:
        """
        Validate required secrets and database configuration.
        In production, missing or placeholder secrets raise a clear error instead of
        silently falling back to insecure defaults.
        """
        if self.APP_ENV == "production":
            if is_placeholder_value(self.SECRET_KEY) or self.SECRET_KEY == DEFAULT_DEV_SECRET or len(self.SECRET_KEY) < 24:
                raise RuntimeError(
                    "Invalid production configuration: SECRET_KEY must be set in backend/.env to a secure random secret (min 24 chars)."
                )
            if is_placeholder_value(self.MONGODB_URI):
                raise RuntimeError(
                    "Invalid production configuration: MONGODB_URI must be configured with valid MongoDB Atlas credentials in backend/.env."
                )
            if not self.DATABASE_NAME or not self.DATABASE_NAME.strip():
                raise RuntimeError(
                    "Invalid production configuration: DATABASE_NAME must not be empty."
                )


settings = Settings()
