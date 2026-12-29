from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user_optional
from app.controllers.navigation_controller import NavigationController
from app.models.user import User
from app.schemas.navigation_schema import NearbyPOIRequest, RouteRequest

router = APIRouter(prefix="/navigation", tags=["Navigation"])


@router.post("/route", summary="Get a driving/walking/cycling route with turn-by-turn directions")
async def get_route(payload: RouteRequest, current_user: User | None = Depends(get_current_user_optional)):
    return await NavigationController.get_route(current_user, payload)


@router.post("/nearby", summary="Find nearby hotels, restaurants, hospitals, petrol pumps, or attractions")
async def find_nearby(payload: NearbyPOIRequest):
    return await NavigationController.find_nearby(payload)
