import random
from datetime import datetime, timedelta, timezone

from app.authentication.jwt_handler import JWTHandler
from app.authentication.password_handler import PasswordHandler
from app.core.exceptions import BadRequestException, ConflictException, UnauthorizedException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth_schema import RegisterRequest
from app.utils.email_service import EmailService

OTP_VALID_MINUTES = 10
RESET_TOKEN_VALID_MINUTES = 15


class AuthService:
    @staticmethod
    def _generate_otp() -> str:
        return f"{random.randint(0, 999999):06d}"

    @staticmethod
    async def register(payload: RegisterRequest) -> User:
        existing = await UserRepository.get_by_email(payload.email)
        if existing:
            raise ConflictException("An account with this email already exists")

        otp = AuthService._generate_otp()
        user = User(
            name=payload.name,
            email=payload.email,
            phone_number=payload.phone_number,
            hashed_password=PasswordHandler.hash_password(payload.password),
            otp_code_hash=PasswordHandler.hash_password(otp),
            otp_expires_at=datetime.now(timezone.utc) + timedelta(minutes=OTP_VALID_MINUTES),
        )
        await UserRepository.create(user)
        EmailService.send_otp_email(user.email, otp)
        return user

    @staticmethod
    async def verify_otp(email: str, otp: str) -> User:
        user = await UserRepository.get_by_email(email)
        if user is None:
            raise BadRequestException("No account found for this email")
        if user.is_email_verified:
            return user
        if not user.otp_code_hash or not user.otp_expires_at:
            raise BadRequestException("No OTP was requested for this account")
        if datetime.now(timezone.utc) > user.otp_expires_at:
            raise BadRequestException("OTP has expired, please request a new one")
        if not PasswordHandler.verify_password(otp, user.otp_code_hash):
            raise BadRequestException("Incorrect OTP")

        user.is_email_verified = True
        user.otp_code_hash = None
        user.otp_expires_at = None
        await user.save()
        return user

    @staticmethod
    async def resend_otp(email: str) -> None:
        user = await UserRepository.get_by_email(email)
        if user is None or user.is_email_verified:
            return  # do not leak account existence/verification state
        otp = AuthService._generate_otp()
        user.otp_code_hash = PasswordHandler.hash_password(otp)
        user.otp_expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_VALID_MINUTES)
        await user.save()
        EmailService.send_otp_email(user.email, otp)

    @staticmethod
    async def authenticate(email: str, password: str) -> User:
        user = await UserRepository.get_by_email(email)
        if user is None or not PasswordHandler.verify_password(password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedException("This account has been deactivated")

        await UserRepository.update_last_login(user)
        return user

    @staticmethod
    def issue_tokens(user: User) -> tuple[str, str]:
        access_token = JWTHandler.create_access_token(str(user.id), {"role": user.role.value})
        refresh_token = JWTHandler.create_refresh_token(str(user.id))
        return access_token, refresh_token

    @staticmethod
    async def refresh_access_token(refresh_token: str) -> str:
        payload = JWTHandler.decode_token(refresh_token, expected_type="refresh")
        user = await UserRepository.get_by_id(payload["sub"])
        if user is None or not user.is_active:
            raise UnauthorizedException("User not found or inactive")
        return JWTHandler.create_access_token(str(user.id), {"role": user.role.value})

    @staticmethod
    async def request_password_reset(email: str) -> None:
        user = await UserRepository.get_by_email(email)
        if user is None:
            return  # do not leak account existence
        reset_token = JWTHandler.create_special_token(str(user.id), "password_reset", RESET_TOKEN_VALID_MINUTES)
        EmailService.send_password_reset_email(user.email, reset_token)

    @staticmethod
    async def reset_password(reset_token: str, new_password: str) -> None:
        payload = JWTHandler.decode_token(reset_token, expected_type="password_reset")
        user = await UserRepository.get_by_id(payload["sub"])
        if user is None:
            raise BadRequestException("Invalid reset token")
        user.hashed_password = PasswordHandler.hash_password(new_password)
        await user.save()

    @staticmethod
    async def change_password(user: User, current_password: str, new_password: str) -> None:
        if not PasswordHandler.verify_password(current_password, user.hashed_password):
            raise BadRequestException("Current password is incorrect")
        user.hashed_password = PasswordHandler.hash_password(new_password)
        await user.save()
