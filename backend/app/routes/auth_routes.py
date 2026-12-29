from fastapi import APIRouter, Depends, Request

from app.authentication.dependencies import get_current_user
from app.controllers.auth_controller import AuthController
from app.middleware.rate_limiter import limiter
from app.models.user import User
from app.schemas.auth_schema import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    VerifyOTPRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", summary="Register a new user and send an email OTP")
@limiter.limit("5/minute")
async def register(request: Request, payload: RegisterRequest):
    return await AuthController.register(payload)


@router.post("/verify-otp", summary="Verify the OTP and receive access/refresh tokens")
@limiter.limit("10/minute")
async def verify_otp(request: Request, payload: VerifyOTPRequest):
    return await AuthController.verify_otp(payload)


@router.post("/resend-otp", summary="Resend the email verification OTP")
@limiter.limit("3/minute")
async def resend_otp(request: Request, payload: ForgotPasswordRequest):
    return await AuthController.resend_otp(payload.email)


@router.post("/login", summary="Log in with email and password")
@limiter.limit("10/minute")
async def login(request: Request, payload: LoginRequest):
    return await AuthController.login(payload)


@router.post("/refresh", summary="Exchange a refresh token for a new access token")
async def refresh(payload: RefreshTokenRequest):
    return await AuthController.refresh(payload)


@router.post("/forgot-password", summary="Request a password reset token by email")
@limiter.limit("5/minute")
async def forgot_password(request: Request, payload: ForgotPasswordRequest):
    return await AuthController.forgot_password(payload)


@router.post("/reset-password", summary="Reset password using a reset token")
@limiter.limit("5/minute")
async def reset_password(request: Request, payload: ResetPasswordRequest):
    return await AuthController.reset_password(payload)


@router.post("/change-password", summary="Change password for the logged-in user")
async def change_password(payload: ChangePasswordRequest, current_user: User = Depends(get_current_user)):
    return await AuthController.change_password(current_user, payload)


@router.get("/me", summary="Get the current authenticated user's profile")
async def me(current_user: User = Depends(get_current_user)):
    return await AuthController.me(current_user)
