import hmac
import re
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from backend.app.core.config import settings
from backend.app.database.connection import db_manager
from backend.app.core.security import (
    hash_password,
    verify_password,
    is_legacy_password_hash,
    validate_password_strength,
    generate_numeric_otp,
    hash_otp,
    verify_otp_hash,
    generate_reset_token,
    hash_reset_token,
    create_access_token,
    decode_access_token,
)
from backend.app.services.email_service import email_service
from backend.app.services.notification_service import notification_service
from backend.app.schemas.user import (
    UserRegister,
    RegisterVerifyOtpRequest,
    ResendOtpRequest,
    UserLogin,
    UserProfileUpdate,
    PrivacySettingsUpdate,
    ForgotPasswordRequest,
    ForgotPasswordVerifyOtpRequest,
    ResetPasswordRequest,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?\d{7,15}$")

_INSTITUTIONAL_KEYWORDS = (
    "academic institution",
    "academic user",
    "university",
    "college",
    "department",
    "institute",
    "school",
    "engineering",
    "faculty",
    "campus",
    "it dept",
    "system administration",
)


def normalize_user_role(role: Optional[str]) -> str:
    """Map non-admin roles ('student' / 'user') consistently to 'user' without altering admin accounts."""
    cleaned = (role or "").strip().lower()
    if cleaned == "admin":
        return "admin"
    return "user"


def resolve_user_location(doc: Optional[dict]) -> Optional[str]:
    """
    Resolve user's geographic location safely without mistaking legacy academic/college
    department names for geographic locations.
    """
    if not doc:
        return None
    explicit = (doc.get("location") or "").strip()
    if explicit:
        return explicit
    legacy_inst = (doc.get("institution") or "").strip()
    if not legacy_inst:
        return None
    low = legacy_inst.lower()
    if any(kw in low for kw in _INSTITUTIONAL_KEYWORDS):
        return None
    return legacy_inst


# Retained empty compatibility object for test harness references; rate limiting is stored in MongoDB `otp_rate_limits`.
_RESET_REQUEST_COOLDOWN: Dict[str, datetime] = {}


def normalize_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid email address.",
        )
    return cleaned


def normalize_phone_number(phone: Optional[str]) -> Optional[str]:
    if not phone or not str(phone).strip():
        return None
    cleaned = re.sub(r"[\s\-().]", "", str(phone).strip())
    if not PHONE_REGEX.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid phone number (7-15 digits, optional leading +).",
        )
    return cleaned


def _format_user_response(user: dict) -> dict:
    resolved_role = normalize_user_role(user.get("role"))
    resolved_location = resolve_user_location(user)
    return {
        "id": str(user["_id"]),
        "name": user.get("name", "User"),
        "email": user["email"],
        "phoneNumber": user.get("phoneNumber"),
        "location": resolved_location,
        "institution": user.get("institution"),
        "role": resolved_role,
        "dailyGoalHours": float(user.get("dailyGoalHours", 4.0)),
        "emailVerified": bool(user.get("emailVerified", True)),
        "accountStatus": user.get("accountStatus", "active"),
    }


class AuthService:
    def __init__(self):
        pass

    def _get_authoritative_admin(self) -> Optional[Tuple[str, str, str]]:
        cfg = settings.get_effective_admin_config()
        if not cfg:
            return None
        boot_email, boot_pass, boot_name = cfg
        if not EMAIL_REGEX.match(boot_email):
            return None
        return boot_email, boot_pass, boot_name

    def _is_protected_admin_doc(self, user: Optional[dict]) -> bool:
        if not user:
            return False
        if user.get("role") == "admin":
            return True
        boot_email = settings.get_effective_admin_email()
        return bool(boot_email and (user.get("email") or "").strip().lower() == boot_email)

    async def init_seed_users(self):
        users_coll = db_manager.get_collection("users")
        pending_coll = db_manager.get_collection("pending_registrations")
        now_iso = datetime.utcnow().isoformat()

        admin_cfg = self._get_authoritative_admin()
        boot_email = admin_cfg[0] if admin_cfg else None

        # Safely demote any legacy or unauthorized role='admin' accounts without deleting user data
        existing_admins = await users_coll.find({"role": "admin"}).to_list(length=None)
        for adm in existing_admins:
            adm_email = (adm.get("email") or "").strip().lower()
            if boot_email is None or adm_email != boot_email:
                await users_coll.update_one(
                    {"_id": adm["_id"]},
                    {"$set": {
                        "role": "user",
                        "isBootstrapAdmin": False,
                        "tokenVersion": int(adm.get("tokenVersion", 1)) + 1,
                        "demotedFromAdminAt": now_iso,
                        "updatedAt": now_iso,
                    }},
                )

        # Safely migrate non-admin legacy 'student' role -> 'user' without deleting or modifying credentials/usage
        legacy_students = await users_coll.find({"role": "student"}).to_list(length=None)
        for stu in legacy_students:
            stu_email = (stu.get("email") or "").strip().lower()
            if boot_email and stu_email == boot_email:
                continue
            await users_coll.update_one(
                {"_id": stu["_id"]},
                {"$set": {"role": "user", "legacyRole": "student", "updatedAt": now_iso}},
            )

        # Create or reconcile the single environment-configured administrator account
        if admin_cfg:
            boot_email, boot_pass, boot_name = admin_cfg
            await pending_coll.delete_many({"email": boot_email})
            existing_boot = await users_coll.find_one({"email": boot_email})
            if not existing_boot:
                await users_coll.insert_one({
                    "_id": str(uuid.uuid4()),
                    "name": boot_name,
                    "email": boot_email,
                    "password": hash_password(boot_pass),
                    "location": "Platform Administration",
                    "role": "admin",
                    "isBootstrapAdmin": True,
                    "dailyGoalHours": 4.0,
                    "emailVerified": True,
                    "accountStatus": "active",
                    "tokenVersion": 1,
                    "createdAt": now_iso,
                })
            else:
                upd: Dict[str, object] = {}
                if existing_boot.get("role") != "admin":
                    upd["role"] = "admin"
                if existing_boot.get("name") != boot_name:
                    upd["name"] = boot_name
                if existing_boot.get("emailVerified") is not True:
                    upd["emailVerified"] = True
                if existing_boot.get("accountStatus") != "active":
                    upd["accountStatus"] = "active"
                if not existing_boot.get("isBootstrapAdmin"):
                    upd["isBootstrapAdmin"] = True
                if not verify_password(boot_pass, existing_boot.get("password", "")):
                    # Invalidate old sessions only when authoritative deployment password changed
                    upd["password"] = hash_password(boot_pass)
                    upd["tokenVersion"] = int(existing_boot.get("tokenVersion", 1)) + 1
                    upd["passwordChangedAt"] = now_iso
                if upd:
                    upd["updatedAt"] = now_iso
                    await users_coll.update_one({"_id": existing_boot["_id"]}, {"$set": upd})

        # Seed ONLY demo user account in non-production development mode (never demo admin)
        if settings.SEED_DEMO_USERS and settings.APP_ENV != "production":
            demo_user = await users_coll.find_one({"email": "student@university.edu"})
            if not demo_user:
                await users_coll.insert_one({
                    "_id": "student-demo-id",
                    "name": "Alex Johnson",
                    "email": "student@university.edu",
                    "password": hash_password("Student@123"),
                    "location": "Bengaluru, India",
                    "role": "user",
                    "dailyGoalHours": 4.0,
                    "emailVerified": True,
                    "accountStatus": "active",
                    "tokenVersion": 1,
                    "createdAt": now_iso,
                })

    # ------------------------------------------------------------------
    # Registration with Email OTP Verification
    # ------------------------------------------------------------------
    async def initiate_registration(self, req: UserRegister) -> dict:
        await self.init_seed_users()
        email = normalize_email(req.email)
        phone_number = normalize_phone_number(getattr(req, "phoneNumber", None))

        if not req.privacyConsent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Privacy and voluntary participation consent is required.",
            )

        is_strong, pwd_err = validate_password_strength(req.password)
        if not is_strong:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pwd_err)

        users_coll = db_manager.get_collection("users")
        boot_email = settings.get_effective_admin_email()
        if boot_email and email == boot_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This email address is reserved and cannot be registered publicly.",
            )
        existing = await users_coll.find_one({"email": email})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email address already exists.",
            )
        if phone_number:
            existing_phone = await users_coll.find_one({"phoneNumber": phone_number})
            if existing_phone:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="An account with this phone number already exists.",
                )

        otp_coll = db_manager.get_collection("email_verification_otps")
        pending_coll = db_manager.get_collection("pending_registrations")

        # Verify SMTP config upfront so missing email config never creates dangling records
        email_service.ensure_configured()

        # Enforce resend cooldown using MongoDB OTP history (never in-memory state)
        now_dt = datetime.utcnow()
        latest_otp = await otp_coll.find_one(
            {"email": email, "purpose": "registration", "used": False, "deliveryStatus": {"$ne": "failed"}},
            sort=[("createdAt", -1)],
        )
        if latest_otp and latest_otp.get("lastSentAt"):
            try:
                last_sent = datetime.fromisoformat(latest_otp["lastSentAt"])
                elapsed = (now_dt - last_sent).total_seconds()
                if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
                    wait_secs = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"Please wait {wait_secs} seconds before requesting a new verification code.",
                    )
            except ValueError:
                pass

        otp_code = generate_numeric_otp(6)
        expires_minutes = settings.OTP_EXPIRY_MINUTES
        now_iso = now_dt.isoformat()
        expires_dt = now_dt + timedelta(minutes=expires_minutes)
        pending_expires_dt = now_dt + timedelta(hours=24)
        otp_id = str(uuid.uuid4())
        resolved_location = (req.location or "").strip() or resolve_user_location({"institution": req.institution}) or ""

        # Public registration strictly creates a normal user account (never admin)
        pending_doc = {
            "name": req.name.strip(),
            "email": email,
            "phoneNumber": phone_number,
            "password": hash_password(req.password),
            "location": resolved_location,
            "role": "user",
            "privacyConsent": True,
            "status": "pending_verification",
            "createdAt": now_iso,
            "updatedAt": now_iso,
            "expiresAt": pending_expires_dt.isoformat(),
            "expiresAtDate": pending_expires_dt,
        }

        try:
            await pending_coll.update_one(
                {"email": email},
                {"$set": pending_doc},
                upsert=True,
            )
            await otp_coll.update_many(
                {"email": email, "used": False},
                {"$set": {"used": True, "invalidatedAt": now_iso}},
            )
            otp_hash, otp_salt = hash_otp(otp_code, email, "registration")
            await otp_coll.insert_one({
                "_id": otp_id,
                "email": email,
                "purpose": "registration",
                "otpHash": otp_hash,
                "otpSalt": otp_salt,
                "attempts": 0,
                "maxAttempts": settings.OTP_MAX_ATTEMPTS,
                "used": False,
                "verified": False,
                "deliveryStatus": "pending",
                "createdAt": now_iso,
                "lastSentAt": now_iso,
                "expiresAt": expires_dt.isoformat(),
                "expiresAtDate": expires_dt,
            })
        except HTTPException:
            raise
        except Exception as db_exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save verification challenge to database. Please try again.",
            ) from db_exc

        try:
            await email_service.send_otp_email(
                to_email=email,
                recipient_name=req.name.strip(),
                otp=otp_code,
                purpose="registration",
                expires_minutes=expires_minutes,
            )
        except Exception:
            # Mark OTP failed & invalidated so no inconsistent active OTP blocks retry
            try:
                await otp_coll.update_one(
                    {"_id": otp_id},
                    {"$set": {"used": True, "deliveryStatus": "failed", "failedAt": datetime.utcnow().isoformat()}},
                )
            except Exception:
                pass
            raise

        await otp_coll.update_one(
            {"_id": otp_id},
            {"$set": {"deliveryStatus": "sent"}},
        )

        return {
            "requiresVerification": True,
            "message": f"A 6-digit verification code has been sent to {email}.",
            "email": email,
            "expiresInSeconds": expires_minutes * 60,
            "resendCooldownSeconds": settings.OTP_RESEND_COOLDOWN_SECONDS,
        }

    async def resend_registration_otp(self, req: ResendOtpRequest) -> dict:
        email = normalize_email(req.email)

        users_coll = db_manager.get_collection("users")
        if await users_coll.find_one({"email": email}):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This email is already verified and registered. Please sign in.",
            )

        pending_coll = db_manager.get_collection("pending_registrations")
        pending = await pending_coll.find_one({"email": email, "status": "pending_verification"})
        if not pending:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No pending registration found for this email. Please register first.",
            )

        otp_coll = db_manager.get_collection("email_verification_otps")
        email_service.ensure_configured()

        now_dt = datetime.utcnow()
        latest_otp = await otp_coll.find_one(
            {"email": email, "deliveryStatus": {"$ne": "failed"}},
            sort=[("createdAt", -1)],
        )
        if latest_otp and latest_otp.get("lastSentAt"):
            try:
                last_sent = datetime.fromisoformat(latest_otp["lastSentAt"])
                elapsed = (now_dt - last_sent).total_seconds()
                if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
                    wait_secs = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"Please wait {wait_secs} seconds before resending the code.",
                    )
            except ValueError:
                pass

        otp_code = generate_numeric_otp(6)
        expires_minutes = settings.OTP_EXPIRY_MINUTES
        now_iso = now_dt.isoformat()
        expires_dt = now_dt + timedelta(minutes=expires_minutes)
        otp_id = str(uuid.uuid4())

        try:
            await otp_coll.update_many(
                {"email": email, "used": False},
                {"$set": {"used": True, "invalidatedAt": now_iso}},
            )
            otp_hash, otp_salt = hash_otp(otp_code, email, "registration")
            await otp_coll.insert_one({
                "_id": otp_id,
                "email": email,
                "purpose": "registration",
                "otpHash": otp_hash,
                "otpSalt": otp_salt,
                "attempts": 0,
                "maxAttempts": settings.OTP_MAX_ATTEMPTS,
                "used": False,
                "verified": False,
                "deliveryStatus": "pending",
                "createdAt": now_iso,
                "lastSentAt": now_iso,
                "expiresAt": expires_dt.isoformat(),
                "expiresAtDate": expires_dt,
            })
        except HTTPException:
            raise
        except Exception as db_exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save verification challenge to database. Please try again.",
            ) from db_exc

        try:
            await email_service.send_otp_email(
                to_email=email,
                recipient_name=pending.get("name", "User"),
                otp=otp_code,
                purpose="registration",
                expires_minutes=expires_minutes,
            )
        except Exception:
            try:
                await otp_coll.update_one(
                    {"_id": otp_id},
                    {"$set": {"used": True, "deliveryStatus": "failed", "failedAt": datetime.utcnow().isoformat()}},
                )
            except Exception:
                pass
            raise

        await otp_coll.update_one({"_id": otp_id}, {"$set": {"deliveryStatus": "sent"}})

        return {
            "requiresVerification": True,
            "message": f"A new 6-digit verification code has been sent to {email}.",
            "email": email,
            "expiresInSeconds": expires_minutes * 60,
            "resendCooldownSeconds": settings.OTP_RESEND_COOLDOWN_SECONDS,
        }

    async def verify_registration_otp(self, req: RegisterVerifyOtpRequest) -> dict:
        email = normalize_email(req.email)
        otp_input = (req.otp or "").strip()
        if not otp_input.isdigit() or len(otp_input) != 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter a valid 6-digit numeric verification code.",
            )

        users_coll = db_manager.get_collection("users")
        if await users_coll.find_one({"email": email}):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Account is already verified and active. Please sign in.",
            )

        otp_coll = db_manager.get_collection("email_verification_otps")
        otp_doc = await otp_coll.find_one(
            {"email": email, "purpose": "registration", "used": False, "deliveryStatus": {"$ne": "failed"}},
            sort=[("createdAt", -1)],
        )
        if not otp_doc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active verification code found. Please request a new code.",
            )

        now_dt = datetime.utcnow()
        now_iso = now_dt.isoformat()
        if datetime.fromisoformat(otp_doc["expiresAt"]) < now_dt:
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": {"used": True, "expiredAt": now_iso}})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification code has expired. Please request a new code.",
            )

        attempts = int(otp_doc.get("attempts", 0))
        max_attempts = int(otp_doc.get("maxAttempts", settings.OTP_MAX_ATTEMPTS))
        if attempts >= max_attempts:
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": {"used": True}})
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum OTP verification attempts exceeded. Please request a new code.",
            )

        if not verify_otp_hash(otp_input, email, "registration", otp_doc["otpSalt"], otp_doc["otpHash"]):
            new_attempts = attempts + 1
            update_fields = {"attempts": new_attempts}
            if new_attempts >= max_attempts:
                update_fields["used"] = True
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": update_fields})
            remaining = max(0, max_attempts - new_attempts)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Invalid verification code. Maximum attempts reached; please request a new code."
                    if remaining == 0
                    else f"Invalid verification code. {remaining} attempt(s) remaining."
                ),
            )

        pending_coll = db_manager.get_collection("pending_registrations")
        pending = await pending_coll.find_one({"email": email, "status": "pending_verification"})
        if not pending:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Pending registration not found or expired. Please register again.",
            )

        pending_phone = pending.get("phoneNumber")
        if pending_phone and await users_coll.find_one({"phoneNumber": pending_phone}):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this phone number already exists.",
            )

        # Create verified user account (always 'user' role)
        user_id = str(uuid.uuid4())
        user_doc = {
            "_id": user_id,
            "name": pending["name"],
            "email": email,
            "phoneNumber": pending_phone,
            "password": pending["password"],
            "location": resolve_user_location(pending) or "",
            "role": "user",
            "dailyGoalHours": 4.0,
            "emailVerified": True,
            "emailVerifiedAt": now_iso,
            "accountStatus": "active",
            "tokenVersion": 1,
            "createdAt": now_iso,
            "lastLoginAt": now_iso,
        }
        await users_coll.insert_one(user_doc)

        # Mark OTP consumed & remove completed pending registration
        await otp_coll.update_one(
            {"_id": otp_doc["_id"]},
            {"$set": {"used": True, "verified": True, "usedAt": now_iso}},
        )
        await pending_coll.delete_one({"email": email})

        token = create_access_token({"sub": user_id, "email": email, "role": "user", "tv": 1})
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": _format_user_response(user_doc),
        }

    # ------------------------------------------------------------------
    # Login & JWT Session Security
    # ------------------------------------------------------------------
    async def login(self, req: UserLogin) -> dict:
        await self.init_seed_users()
        email = normalize_email(req.email)
        users_coll = db_manager.get_collection("users")
        user = await users_coll.find_one({"email": email})

        if not user:
            # Check if there is an unverified pending registration
            pending_coll = db_manager.get_collection("pending_registrations")
            pending = await pending_coll.find_one({"email": email, "status": "pending_verification"})
            if pending and verify_password(req.password, pending.get("password", "")):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your email address is not verified yet. Please verify the OTP sent to your email or register again.",
                )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
            )

        if not verify_password(req.password, user.get("password", "")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
            )

        if user.get("emailVerified") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email address is not verified. Please complete email verification before signing in.",
            )

        if user.get("accountStatus", "active") != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is currently inactive or suspended.",
            )

        now_iso = datetime.utcnow().isoformat()
        update_fields = {"lastLoginAt": now_iso}
        # Transparently upgrade legacy static-salt password hash to unique-salt PBKDF2 upon login
        if is_legacy_password_hash(user.get("password", "")):
            update_fields["password"] = hash_password(req.password)
        await users_coll.update_one({"_id": user["_id"]}, {"$set": update_fields})

        user_id = str(user["_id"])
        role = normalize_user_role(user.get("role"))
        token_version = int(user.get("tokenVersion", 1))
        token = create_access_token({
            "sub": user_id,
            "email": user["email"],
            "role": role,
            "tv": token_version,
        })
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": _format_user_response(user),
        }

    async def get_current_user(self, token: str = Depends(oauth2_scheme)) -> dict:
        payload = decode_access_token(token)
        if not payload or "sub" not in payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            )

        users_coll = db_manager.get_collection("users")
        user = await users_coll.find_one({"_id": payload["sub"]})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found.",
            )

        if user.get("accountStatus", "active") != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated.",
            )

        if user.get("emailVerified") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email verification required.",
            )

        # Invalidate tokens issued prior to a password reset
        current_tv = int(user.get("tokenVersion", 1))
        token_tv = payload.get("tv", 1)
        if int(token_tv) != current_tv:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session invalidated after password change. Please sign in again.",
            )

        return _format_user_response(user)

    async def get_current_admin(self, token: str = Depends(oauth2_scheme)) -> dict:
        current_user = await self.get_current_user(token)
        boot_email = settings.get_effective_admin_email()
        if not boot_email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator account is not configured on this server.",
            )
        user_email = (current_user.get("email") or "").strip().lower()
        if current_user.get("role") != "admin" or user_email != boot_email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator authorization required. Only the configured fixed administrator may access this resource.",
            )
        return current_user

    # ------------------------------------------------------------------
    # Forgot Password & Secure Reset with Email OTP
    # ------------------------------------------------------------------
    async def initiate_password_reset(self, req: ForgotPasswordRequest) -> dict:
        email = normalize_email(req.email)
        # Ensure SMTP configuration exists; never fake successful delivery
        email_service.ensure_configured()

        now_dt = datetime.utcnow()
        now_iso = now_dt.isoformat()
        rate_coll = db_manager.get_collection("otp_rate_limits")
        rate_doc = await rate_coll.find_one({"email": email, "purpose": "password_reset"})
        if rate_doc and rate_doc.get("lastRequestAt"):
            try:
                last_req = datetime.fromisoformat(rate_doc["lastRequestAt"])
                elapsed = (now_dt - last_req).total_seconds()
                if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
                    wait_secs = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"Please wait {wait_secs} seconds before requesting another password reset code.",
                    )
            except ValueError:
                pass

        cooldown_expires_dt = now_dt + timedelta(seconds=max(settings.OTP_RESEND_COOLDOWN_SECONDS * 2, 120))
        await rate_coll.update_one(
            {"email": email, "purpose": "password_reset"},
            {
                "$set": {
                    "email": email,
                    "purpose": "password_reset",
                    "lastRequestAt": now_iso,
                    "expiresAtDate": cooldown_expires_dt,
                }
            },
            upsert=True,
        )

        users_coll = db_manager.get_collection("users")
        user = await users_coll.find_one({"email": email})
        expires_minutes = settings.OTP_EXPIRY_MINUTES

        # Do not issue OTP reset challenges for the fixed bootstrap administrator account
        if user and user.get("accountStatus", "active") == "active" and not self._is_protected_admin_doc(user):
            otp_coll = db_manager.get_collection("password_reset_otps")
            otp_code = generate_numeric_otp(6)
            expires_dt = now_dt + timedelta(minutes=expires_minutes)
            otp_id = str(uuid.uuid4())

            try:
                await otp_coll.update_many(
                    {"email": email, "used": False},
                    {"$set": {"used": True, "invalidatedAt": now_iso}},
                )
                otp_hash, otp_salt = hash_otp(otp_code, email, "password_reset")
                await otp_coll.insert_one({
                    "_id": otp_id,
                    "email": email,
                    "userId": str(user["_id"]),
                    "purpose": "password_reset",
                    "otpHash": otp_hash,
                    "otpSalt": otp_salt,
                    "attempts": 0,
                    "maxAttempts": settings.OTP_MAX_ATTEMPTS,
                    "otpConsumed": False,
                    "verified": False,
                    "used": False,
                    "deliveryStatus": "pending",
                    "resetTokenHash": None,
                    "resetTokenUsed": False,
                    "createdAt": now_iso,
                    "lastSentAt": now_iso,
                    "expiresAt": expires_dt.isoformat(),
                    "expiresAtDate": expires_dt,
                })
            except HTTPException:
                raise
            except Exception as db_exc:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to persist password reset challenge in database.",
                ) from db_exc

            try:
                await email_service.send_otp_email(
                    to_email=email,
                    recipient_name=user.get("name", "User"),
                    otp=otp_code,
                    purpose="password_reset",
                    expires_minutes=expires_minutes,
                )
            except Exception:
                # Roll back OTP availability and rate limit on SMTP delivery failure
                try:
                    await otp_coll.update_one(
                        {"_id": otp_id},
                        {"$set": {"used": True, "deliveryStatus": "failed", "failedAt": datetime.utcnow().isoformat()}},
                    )
                    await rate_coll.delete_many({"email": email, "purpose": "password_reset"})
                except Exception:
                    pass
                raise

            await otp_coll.update_one({"_id": otp_id}, {"$set": {"deliveryStatus": "sent"}})

        # Non-enumerating public response
        return {
            "message": "If an account exists for this email address, a 6-digit password reset code has been sent.",
            "expiresInSeconds": expires_minutes * 60,
            "resendCooldownSeconds": settings.OTP_RESEND_COOLDOWN_SECONDS,
        }

    async def verify_password_reset_otp(self, req: ForgotPasswordVerifyOtpRequest) -> dict:
        email = normalize_email(req.email)
        otp_input = (req.otp or "").strip()
        if not otp_input.isdigit() or len(otp_input) != 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter a valid 6-digit verification code.",
            )

        otp_coll = db_manager.get_collection("password_reset_otps")
        otp_doc = await otp_coll.find_one(
            {"email": email, "used": False, "otpConsumed": False, "deliveryStatus": {"$ne": "failed"}},
            sort=[("createdAt", -1)],
        )
        if not otp_doc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification code.",
            )

        now_dt = datetime.utcnow()
        now_iso = now_dt.isoformat()
        if datetime.fromisoformat(otp_doc["expiresAt"]) < now_dt:
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": {"used": True, "expiredAt": now_iso}})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification code has expired. Please request a new one.",
            )

        attempts = int(otp_doc.get("attempts", 0))
        max_attempts = int(otp_doc.get("maxAttempts", settings.OTP_MAX_ATTEMPTS))
        if attempts >= max_attempts:
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": {"used": True}})
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum verification attempts exceeded. Please request a new code.",
            )

        if not verify_otp_hash(otp_input, email, "password_reset", otp_doc["otpSalt"], otp_doc["otpHash"]):
            new_attempts = attempts + 1
            update_fields = {"attempts": new_attempts}
            if new_attempts >= max_attempts:
                update_fields["used"] = True
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": update_fields})
            remaining = max(0, max_attempts - new_attempts)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Invalid verification code. Maximum attempts reached; please request a new code."
                    if remaining == 0
                    else f"Invalid verification code. {remaining} attempt(s) remaining."
                ),
            )

        reset_token = generate_reset_token()
        reset_expires_dt = now_dt + timedelta(minutes=10)
        await otp_coll.update_one(
            {"_id": otp_doc["_id"]},
            {"$set": {
                "otpConsumed": True,
                "verified": True,
                "verifiedAt": now_iso,
                "resetTokenHash": hash_reset_token(reset_token),
                "resetTokenUsed": False,
                "resetExpiresAt": reset_expires_dt.isoformat(),
            }},
        )

        return {
            "verified": True,
            "resetToken": reset_token,
            "message": "Verification successful. Enter your new password.",
        }

    async def reset_password(self, req: ResetPasswordRequest) -> dict:
        email = normalize_email(req.email)

        if req.newPassword != req.confirmPassword:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password and confirm password do not match.",
            )

        is_strong, pwd_err = validate_password_strength(req.newPassword)
        if not is_strong:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pwd_err)

        otp_coll = db_manager.get_collection("password_reset_otps")
        otp_doc = await otp_coll.find_one(
            {"email": email, "verified": True, "used": False, "resetTokenUsed": False},
            sort=[("createdAt", -1)],
        )
        if not otp_doc or not otp_doc.get("resetTokenHash"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset session. Please verify OTP again.",
            )

        now_dt = datetime.utcnow()
        if datetime.fromisoformat(otp_doc["resetExpiresAt"]) < now_dt:
            await otp_coll.update_one({"_id": otp_doc["_id"]}, {"$set": {"used": True, "resetTokenUsed": True}})
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset authorization has expired. Please start again.",
            )

        expected_token_hash = hash_reset_token(req.resetToken)
        if not hmac.compare_digest(expected_token_hash, otp_doc["resetTokenHash"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid password reset authorization token.",
            )

        users_coll = db_manager.get_collection("users")
        user = await users_coll.find_one({"email": email})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to reset password for this account.",
            )
        if self._is_protected_admin_doc(user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator credentials are controlled exclusively via backend environment configuration.",
            )

        now_iso = now_dt.isoformat()
        new_tv = int(user.get("tokenVersion", 1)) + 1
        await users_coll.update_one(
            {"_id": user["_id"]},
            {"$set": {
                "password": hash_password(req.newPassword),
                "tokenVersion": new_tv,
                "passwordChangedAt": now_iso,
            }},
        )

        # Invalidate all password-reset OTPs & reset tokens for this user
        await otp_coll.update_many(
            {"email": email, "used": False},
            {"$set": {"used": True, "resetTokenUsed": True, "completedAt": now_iso}},
        )

        try:
            await notification_service.send_notification(
                user_id=str(user["_id"]),
                title="Password Changed Successfully",
                body="Your RESILIFY account password was updated. If you did not perform this change, contact support immediately.",
                notif_type="account_security",
                send_push=True,
            )
        except Exception:
            pass

        return {
            "message": "Your password has been updated successfully. Please sign in with your new password."
        }

    # ------------------------------------------------------------------
    # Profile & Account Deletion
    # ------------------------------------------------------------------
    async def update_profile(self, user_id: str, req: UserProfileUpdate) -> dict:
        users_coll = db_manager.get_collection("users")
        existing = await users_coll.find_one({"_id": user_id})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

        if self._is_protected_admin_doc(existing):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator name, email, role, and password are fixed via backend environment configuration and cannot be modified here.",
            )

        update_data = {}
        if req.name:
            update_data["name"] = req.name.strip()
        if req.location is not None:
            update_data["location"] = req.location.strip()
        elif req.institution is not None:
            update_data["location"] = req.institution.strip()
        if req.dailyGoalHours is not None:
            update_data["dailyGoalHours"] = req.dailyGoalHours
        if req.password:
            is_strong, pwd_err = validate_password_strength(req.password)
            if not is_strong:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pwd_err)
            update_data["password"] = hash_password(req.password)
            update_data["tokenVersion"] = int(existing.get("tokenVersion", 1)) + 1

        if update_data:
            update_data["updatedAt"] = datetime.utcnow().isoformat()
            await users_coll.update_one({"_id": user_id}, {"$set": update_data})

        user = await users_coll.find_one({"_id": user_id})
        return _format_user_response(user)

    async def get_privacy_settings(self, user_id: str) -> dict:
        coll = db_manager.get_collection("privacy_settings")
        doc = await coll.find_one({"userId": user_id})
        if not doc:
            return {
                "storeUsageHistory": True,
                "anonymousModelContribution": True,
                "recommendationCaching": True,
                "updatedAt": None,
            }
        return {
            "storeUsageHistory": bool(doc.get("storeUsageHistory", True)),
            "anonymousModelContribution": bool(doc.get("anonymousModelContribution", True)),
            "recommendationCaching": bool(doc.get("recommendationCaching", True)),
            "updatedAt": doc.get("updatedAt"),
        }

    async def update_privacy_settings(self, user_id: str, req: PrivacySettingsUpdate) -> dict:
        coll = db_manager.get_collection("privacy_settings")
        now_iso = datetime.utcnow().isoformat()
        payload = {
            "userId": user_id,
            "storeUsageHistory": bool(req.storeUsageHistory),
            "anonymousModelContribution": bool(req.anonymousModelContribution),
            "recommendationCaching": bool(req.recommendationCaching),
            "updatedAt": now_iso,
        }
        await coll.update_one(
            {"userId": user_id},
            {"$set": payload, "$setOnInsert": {"createdAt": now_iso}},
            upsert=True,
        )
        return payload

    async def delete_account(self, user_id: str) -> bool:
        users_coll = db_manager.get_collection("users")
        target = await users_coll.find_one({"_id": user_id})
        if self._is_protected_admin_doc(target):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The configured administrator account is permanently protected and cannot be deleted.",
            )
        for cname in (
            "usage_records",
            "sentiment_analyses",
            "cyberbullying_analyses",
            "wellbeing_scores",
            "recommendations",
            "app_usage_limits",
            "mobile_devices",
            "usage_alert_events",
            "privacy_settings",
            "notifications",
            "fcm_tokens",
        ):
            await db_manager.get_collection(cname).delete_many({"userId": user_id})

        await users_coll.delete_one({"_id": user_id})
        return True


auth_service = AuthService()
