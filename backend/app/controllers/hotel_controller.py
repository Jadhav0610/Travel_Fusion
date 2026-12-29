from app.schemas.hotel_schema import HotelCreateRequest, HotelRecommendationQuery, HotelUpdateRequest
from app.services.hotel_analytics_service import HotelAnalyticsService
from app.services.hotel_service import HotelService
from app.utils.response import paginated_response, success_response


class HotelController:
    @staticmethod
    async def get_hotel(hotel_id: str) -> dict:
        hotel = await HotelService.get_hotel(hotel_id)
        return success_response(hotel.model_dump(mode="json"))

    @staticmethod
    async def create_hotel(payload: HotelCreateRequest) -> dict:
        hotel = await HotelService.create_hotel(payload)
        return success_response(hotel.model_dump(mode="json"), message="Hotel created")

    @staticmethod
    async def update_hotel(hotel_id: str, payload: HotelUpdateRequest) -> dict:
        hotel = await HotelService.update_hotel(hotel_id, payload)
        return success_response(hotel.model_dump(mode="json"), message="Hotel updated")

    @staticmethod
    async def delete_hotel(hotel_id: str) -> dict:
        await HotelService.delete_hotel(hotel_id)
        return success_response(message="Hotel deleted")

    @staticmethod
    async def recommend(query: HotelRecommendationQuery) -> dict:
        hotels = await HotelService.recommend(query)
        return success_response([h.model_dump(mode="json") for h in hotels])

    @staticmethod
    async def list_by_city(city: str, page: int, page_size: int) -> dict:
        items, total = await HotelService.list_by_city(city, page, page_size)
        return paginated_response([i.model_dump(mode="json") for i in items], total, page, page_size)

    @staticmethod
    async def list_states() -> dict:
        return success_response(await HotelService.list_states())

    @staticmethod
    async def list_cities(state: str | None, limit: int) -> dict:
        return success_response(await HotelService.list_cities(state, limit))

    @staticmethod
    async def browse(page: int, page_size: int, **filters) -> dict:
        items, total = await HotelService.browse(page=page, page_size=page_size, **filters)
        return paginated_response([h.model_dump(mode="json") for h in items], total, page, page_size)

    @staticmethod
    async def demand_insights() -> dict:
        return success_response(HotelAnalyticsService.get_demand_insights())
