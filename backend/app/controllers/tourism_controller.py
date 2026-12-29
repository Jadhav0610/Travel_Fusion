from app.models.user import User
from app.services.tourism_service import TourismService
from app.utils.response import paginated_response, success_response


class TourismController:
    @staticmethod
    async def list_places(
        state: str | None, category: str | None, page: int, page_size: int, city: str | None = None, q: str | None = None, sort: str = "popular"
    ) -> dict:
        items, total = await TourismService.list_places(state, category, page, page_size, city=city, q=q, sort=sort)
        return paginated_response([i.model_dump(mode="json") for i in items], total, page, page_size)

    @staticmethod
    async def get_place(place_id: str) -> dict:
        place = await TourismService.get_place(place_id)
        return success_response(place.model_dump(mode="json"))

    @staticmethod
    async def recommendations(current_user: User, state: str | None) -> dict:
        items = await TourismService.get_personalized_recommendations(current_user, state)
        return success_response([i.model_dump(mode="json") for i in items])

    @staticmethod
    async def hidden_gems(state: str | None, city: str | None, category: str | None, q: str | None, page: int, page_size: int) -> dict:
        items, total = await TourismService.hidden_gems(state, page_size, city=city, category=category, q=q, page=page)
        return paginated_response([i.model_dump(mode="json") for i in items], total, page, page_size)

    @staticmethod
    async def list_states() -> dict:
        return success_response(await TourismService.list_states())

    @staticmethod
    async def list_cities(state: str | None, limit: int) -> dict:
        return success_response(await TourismService.list_cities(state, limit))

    @staticmethod
    async def category_counts(state: str | None, city: str | None, hidden_gems_only: bool) -> dict:
        return success_response(await TourismService.category_counts(state, city, hidden_gems_only))
