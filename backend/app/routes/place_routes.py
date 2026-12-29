from fastapi import APIRouter, Query

from app.services.place_service import PlaceService
from app.utils.response import paginated_response, success_response

router = APIRouter(prefix="/places", tags=["Places (OpenStreetMap, all India)"])


@router.get("/states", summary="States/UTs with place counts per category")
async def list_states():
    return success_response(await PlaceService.list_states())


@router.get("/cities", summary="Cities/towns with place counts per category, optionally within a state")
async def list_cities(state: str | None = None, q: str | None = None, limit: int = Query(default=500, ge=1, le=5000)):
    return success_response(await PlaceService.list_cities(state, q, limit))


@router.get("/in-bounds", summary="Lightweight map markers inside a lat/lon bounding box")
async def in_bounds(
    south: float = Query(ge=-90, le=90),
    west: float = Query(ge=-180, le=180),
    north: float = Query(ge=-90, le=90),
    east: float = Query(ge=-180, le=180),
    categories: str | None = Query(default=None, description="comma-separated: hotel,restaurant,hospital,petrol_pump,attraction"),
):
    return success_response(await PlaceService.in_bounds(south, west, north, east, categories))


@router.get("", summary="Search places by state, city, category and name")
async def search_places(
    state: str | None = None,
    city: str | None = None,
    categories: str | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=200),
):
    items, total = await PlaceService.search(state, city, categories, q, page, page_size)
    return paginated_response([p.model_dump(mode="json") for p in items], total, page, page_size)


@router.get("/{place_id}", summary="Get a single place")
async def get_place(place_id: str):
    place = await PlaceService.get(place_id)
    return success_response(place.model_dump(mode="json"))
