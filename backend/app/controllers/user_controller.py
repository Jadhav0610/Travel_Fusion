from app.models.user import User
from app.schemas.user_schema import UserResponse, UserUpdateRequest
from app.services.user_service import UserService
from app.utils.response import success_response


class UserController:
    @staticmethod
    async def update_profile(current_user: User, payload: UserUpdateRequest) -> dict:
        user = await UserService.update_profile(current_user, payload)
        return success_response(UserResponse.from_document(user).model_dump(), message="Profile updated")

    @staticmethod
    async def get_history(current_user: User) -> dict:
        history = await UserService.get_travel_history(str(current_user.id))
        return success_response(history)

    @staticmethod
    async def deactivate(current_user: User) -> dict:
        await UserService.deactivate_account(current_user)
        return success_response(message="Account deactivated")
