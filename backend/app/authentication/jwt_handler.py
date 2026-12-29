from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from jose import JWTError, jwt

from app.configuration.settings import settings
from app.core.exceptions import UnauthorizedException


class JWTHandler:
    @staticmethod
    def create_access_token(subject: str, extra_claims: Optional[dict[str, Any]] = None) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = {"sub": subject, "exp": expire, "type": "access"}
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    @staticmethod
    def create_refresh_token(subject: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        payload = {"sub": subject, "exp": expire, "type": "refresh"}
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    @staticmethod
    def decode_token(token: str, expected_type: Optional[str] = None) -> dict:
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        except JWTError:
            raise UnauthorizedException("Invalid or expired token")

        if expected_type and payload.get("type") != expected_type:
            raise UnauthorizedException(f"Expected a {expected_type} token")

        return payload

    @staticmethod
    def create_special_token(subject: str, token_type: str, minutes_valid: int) -> str:
        """Used for one-off tokens like password reset / email verification / OTP."""
        expire = datetime.now(timezone.utc) + timedelta(minutes=minutes_valid)
        payload = {"sub": subject, "exp": expire, "type": token_type}
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
