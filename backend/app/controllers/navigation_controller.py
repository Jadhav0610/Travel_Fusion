from app.models.user import User
from app.schemas.navigation_schema import NearbyPOIRequest, RouteRequest
from app.services.navigation_service import NavigationService
from app.utils.response import success_response


class NavigationController:
    @staticmethod
    async def get_route(current_user: User | None, payload: RouteRequest) -> dict:
        route = await NavigationService.get_route(str(current_user.id) if current_user else None, payload)
        return success_response(route.model_dump(mode="json"))

    @staticmethod
    async def find_nearby(payload: NearbyPOIRequest) -> dict:
        results = await NavigationService.find_nearby(payload)
        return success_response(results)
