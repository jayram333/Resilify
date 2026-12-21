import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple
from jose import jwt
from backend.app.core.config import settings

LEGACY_STATIC_SALT = "resilify_salt_academic_2026"


def hash_password(password: str) -> str:
    """
    Hash password using PBKDF2-HMAC-SHA256 with a unique 16-byte cryptographic salt per password.
    Format: pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>
    """
    iterations = 150_000
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def is_legacy_password_hash(hashed_password: str) -> bool:
    return bool(hashed_password) and not hashed_password.startswith("pbkdf2_sha256$") and not hashed_password.startswith("$2")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not plain_password or not hashed_password:
        return False

    # Modern unique-salt PBKDF2 format
    if hashed_password.startswith("pbkdf2_sha256$"):
        try:
            _, iter_str, salt_hex, expected_hex = hashed_password.split("$", 3)
            iterations = int(iter_str)
            salt = bytes.fromhex(salt_hex)
            dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
            return hmac.compare_digest(dk.hex(), expected_hex)
        except Exception:
            return False

    # Optional bcrypt compatibility if any existing records use bcrypt
    if hashed_password.startswith("$2"):
        try:
            import bcrypt
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            return False

    # Backwards-compatible verification for legacy records
    legacy_hash = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        LEGACY_STATIC_SALT.encode("utf-8"),
        100_000,
    ).hex()
    return hmac.compare_digest(legacy_hash, hashed_password)


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Enforces strong password policy:
    - Minimum 8 characters
    - At least 1 uppercase letter, 1 lowercase letter, 1 digit, and 1 special character
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?`~]", password):
        return False, "Password must contain at least one special character (e.g., @, #, $, !)."
    return True, ""


def generate_numeric_otp(length: int = 6) -> str:
    """Generate a cryptographically secure numeric OTP."""
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def hash_otp(otp: str, email: str, purpose: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """
    Compute a salted HMAC-SHA256 digest of the OTP bound to normalized email and purpose.
    Plain-text OTPs are never persisted or logged.
    """
    salt_val = salt or secrets.token_hex(16)
    msg = f"{purpose}:{email.strip().lower()}:{salt_val}:{otp.strip()}".encode("utf-8")
    digest = hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return digest, salt_val


def verify_otp_hash(otp: str, email: str, purpose: str, salt: str, expected_hash: str) -> bool:
    if not otp or not salt or not expected_hash:
        return False
    computed, _ = hash_otp(otp, email, purpose, salt=salt)
    return hmac.compare_digest(computed, expected_hash)


def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)


def hash_reset_token(token: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        f"reset:{token}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except Exception:
        return None
