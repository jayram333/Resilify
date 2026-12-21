from pydantic import BaseModel, Field
from typing import Optional


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=120)
    phoneNumber: Optional[str] = Field(None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)
    location: Optional[str] = Field(None, max_length=120)
    # Deprecated compatibility field for older clients
    institution: Optional[str] = Field(None, max_length=120)
    privacyConsent: bool = True


class RegisterVerifyOtpRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    otp: str = Field(..., min_length=6, max_length=6)


class ResendOtpRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)


class UserLogin(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)


class ForgotPasswordVerifyOtpRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    otp: str = Field(..., min_length=6, max_length=6)


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    resetToken: str = Field(..., min_length=10)
    newPassword: str = Field(..., min_length=8, max_length=128)
    confirmPassword: str = Field(..., min_length=8, max_length=128)


class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    # Deprecated compatibility field for older clients
    institution: Optional[str] = None
    dailyGoalHours: Optional[float] = None
    password: Optional[str] = None


class PrivacySettingsUpdate(BaseModel):
    storeUsageHistory: bool = True
    anonymousModelContribution: bool = True
    recommendationCaching: bool = True


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phoneNumber: Optional[str] = None
    location: Optional[str] = None
    # Preserved optional reference for existing records
    institution: Optional[str] = None
    role: str
    dailyGoalHours: float = 4.0
    emailVerified: bool = True
    accountStatus: str = "active"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
