from fastapi import APIRouter, Depends
from backend.app.core.config import settings
from backend.app.services.email_service import email_service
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
from backend.app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register")
@router.post("/register/send-otp")
async def register(req: UserRegister):
    """Initiate user registration and dispatch a 6-digit email verification OTP."""
    return await auth_service.initiate_registration(req)


@router.post("/register/resend-otp")
async def resend_registration_otp(req: ResendOtpRequest):
    """Resend registration email OTP subject to cooldown limits."""
    return await auth_service.resend_registration_otp(req)


@router.post("/register/verify-otp")
async def verify_registration_otp(req: RegisterVerifyOtpRequest):
    """Verify registration OTP, create verified user account, and issue JWT."""
    return await auth_service.verify_registration_otp(req)


@router.post("/login")
async def login(req: UserLogin):
    return await auth_service.login(req)


@router.get("/me")
async def get_me(current_user: dict = Depends(auth_service.get_current_user)):
    return current_user


@router.put("/profile")
async def update_profile(req: UserProfileUpdate, current_user: dict = Depends(auth_service.get_current_user)):
    return await auth_service.update_profile(current_user["id"], req)


@router.get("/privacy")
async def get_privacy_settings(current_user: dict = Depends(auth_service.get_current_user)):
    return await auth_service.get_privacy_settings(current_user["id"])


@router.put("/privacy")
async def update_privacy_settings(req: PrivacySettingsUpdate, current_user: dict = Depends(auth_service.get_current_user)):
    return await auth_service.update_privacy_settings(current_user["id"], req)


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    """Send a 6-digit password reset OTP to the registered email address."""
    return await auth_service.initiate_password_reset(req)


@router.post("/forgot-password/verify-otp")
async def verify_forgot_password_otp(req: ForgotPasswordVerifyOtpRequest):
    """Verify password-reset OTP and return a short-lived single-use reset authorization."""
    return await auth_service.verify_password_reset_otp(req)


@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest):
    """Reset user password after OTP verification and invalidate prior tokens."""
    return await auth_service.reset_password(req)


@router.get("/email-status")
async def get_email_delivery_status():
    """Returns safe non-secret SMTP readiness flag for UI status checks."""
    diag = email_service.get_safe_diagnostics()
    return {
        "configured": diag["configured"],
        "deliveryChannel": diag["deliveryChannel"],
    }


@router.get("/login-options")
async def get_login_options():
    """Returns safe non-secret feature flags indicating development demo login availability."""
    is_prod = (settings.APP_ENV or "development").strip().lower() == "production"
    return {
        "environment": "production" if is_prod else "development",
        "devAdminDemoEnabled": settings.is_dev_demo_admin_active(),
        "devUserDemoEnabled": bool(not is_prod and settings.SEED_DEMO_USERS),
        "devStudentDemoEnabled": bool(not is_prod and settings.SEED_DEMO_USERS),
        "adminConfigured": bool(settings.get_effective_admin_email()),
    }


@router.delete("/delete-account")
async def delete_account(current_user: dict = Depends(auth_service.get_current_user)):
    await auth_service.delete_account(current_user["id"])
    return {"message": "Account and all associated records permanently purged."}
