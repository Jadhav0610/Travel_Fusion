from fastapi import APIRouter, Depends, Query

from app.authentication.dependencies import get_current_user
from app.controllers.tourism_controller import TourismController
from app.models.user import User

router = APIRouter(prefix="/tourist-places", tags=["Tourism"])


@router.get("", summary="List tourist attractions, filtered by state/city/category/name; sort=popular|name")
async def list_places(
    state: str | None = None,
    city: str | None = None,
    category: str | None = None,
    q: str | None = None,
    sort: str = Query(default="popular", pattern="^(popular|name)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return await TourismController.list_places(state, category, page, page_size, city=city, q=q, sort=sort)


@router.get("/hidden-gems", summary="Lesser-known attractions off the beaten path, filtered by state/city/category/name")
async def hidden_gems(
    state: str | None = None,
    city: str | None = None,
    category: str | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
):
    return await TourismController.hidden_gems(state, city, category, q, page, page_size)


@router.get("/states", summary="States with attraction and hidden-gem counts")
async def list_states():
    return await TourismController.list_states()


@router.get("/cities", summary="Cities with attraction and hidden-gem counts, optionally within a state")
async def list_cities(state: str | None = None, limit: int = Query(default=3000, ge=1, le=5000)):
    return await TourismController.list_cities(state, limit)


@router.get("/category-counts", summary="Attractions per category for the current state/city filter")
async def category_counts(state: str | None = None, city: str | None = None, hidden_gems: bool = False):
    return await TourismController.category_counts(state, city, hidden_gems)


@router.get("/recommendations", summary="Personalized attraction recommendations for the logged-in user")
async def recommendations(state: str | None = None, current_user: User = Depends(get_current_user)):
    return await TourismController.recommendations(current_user, state)


@router.get("/{place_id}", summary="Get a single tourist place by ID")
async def get_place(place_id: str):
    return await TourismController.get_place(place_id)
