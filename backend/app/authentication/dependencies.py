from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.authentication.jwt_handler import JWTHandler
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> User:
    if credentials is None:
        raise UnauthorizedException("Missing bearer token")

    payload = JWTHandler.decode_token(credentials.credentials, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Invalid token payload")

    user = await User.get(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedException("User not found or inactive")

    return user


async def get_current_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenException("Admin privileges required")
    return current_user


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> User | None:
    """For endpoints usable by both guests and logged-in users (e.g. route lookups),
    where a token — if present — just personalizes the response (here: attaches user_id)."""
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials)
    except UnauthorizedException:
        return None
