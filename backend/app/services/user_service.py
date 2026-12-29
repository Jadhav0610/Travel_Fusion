from app.models.favorite import Favorite
from app.models.prediction import Prediction
from app.models.trip import Trip
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import UserUpdateRequest


class UserService:
    @staticmethod
    async def update_profile(user: User, payload: UserUpdateRequest) -> User:
        updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
        if not updates:
            return user
        return await UserRepository.update(user, updates)

    @staticmethod
    async def get_travel_history(user_id: str) -> dict:
        trips = await Trip.find(Trip.user_id == user_id).sort("-created_at").to_list()
        predictions = await Prediction.find(Prediction.user_id == user_id).sort("-created_at").to_list()
        favorites = await Favorite.find(Favorite.user_id == user_id).to_list()
        return {
            "trips": [t.model_dump(mode="json") for t in trips],
            "predictions": [p.model_dump(mode="json") for p in predictions],
            "favorites": [f.model_dump(mode="json") for f in favorites],
        }

    @staticmethod
    async def deactivate_account(user: User) -> None:
        user.is_active = False
        await user.save()
