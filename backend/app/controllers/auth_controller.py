from app.models.user import User
from app.schemas.auth_schema import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyOTPRequest,
)
from app.schemas.user_schema import UserResponse
from app.services.auth_service import AuthService
from app.utils.response import success_response


class AuthController:
    @staticmethod
    async def register(payload: RegisterRequest) -> dict:
        user = await AuthService.register(payload)
        return success_response(
            UserResponse.from_document(user).model_dump(),
            message="Registration successful. Please verify the OTP sent to your email.",
        )

    @staticmethod
    async def verify_otp(payload: VerifyOTPRequest) -> dict:
        user = await AuthService.verify_otp(payload.email, payload.otp)
        access_token, refresh_token = AuthService.issue_tokens(user)
        return success_response(
            TokenResponse(access_token=access_token, refresh_token=refresh_token).model_dump(),
            message="Email verified successfully",
        )

    @staticmethod
    async def resend_otp(email: str) -> dict:
        await AuthService.resend_otp(email)
        return success_response(message="If an unverified account exists, a new OTP has been sent")

    @staticmethod
    async def login(payload: LoginRequest) -> dict:
        user = await AuthService.authenticate(payload.email, payload.password)
        access_token, refresh_token = AuthService.issue_tokens(user)
        return success_response(
            TokenResponse(access_token=access_token, refresh_token=refresh_token).model_dump(),
            message="Login successful",
        )

    @staticmethod
    async def refresh(payload: RefreshTokenRequest) -> dict:
        access_token = await AuthService.refresh_access_token(payload.refresh_token)
        return success_response({"access_token": access_token, "token_type": "bearer"}, message="Token refreshed")

    @staticmethod
    async def forgot_password(payload: ForgotPasswordRequest) -> dict:
        await AuthService.request_password_reset(payload.email)
        return success_response(message="If an account exists for this email, a reset link has been sent")

    @staticmethod
    async def reset_password(payload: ResetPasswordRequest) -> dict:
        await AuthService.reset_password(payload.reset_token, payload.new_password)
        return success_response(message="Password has been reset successfully")

    @staticmethod
    async def change_password(current_user: User, payload: ChangePasswordRequest) -> dict:
        await AuthService.change_password(current_user, payload.current_password, payload.new_password)
        return success_response(message="Password changed successfully")

    @staticmethod
    async def me(current_user: User) -> dict:
        return success_response(UserResponse.from_document(current_user).model_dump())
