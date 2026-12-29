from fastapi import APIRouter, Depends, Query

from app.authentication.dependencies import get_current_admin_user
from app.controllers.hotel_controller import HotelController
from app.models.user import User
from app.schemas.hotel_schema import HotelCreateRequest, HotelRecommendationQuery, HotelUpdateRequest

router = APIRouter(prefix="/hotels", tags=["Hotels"])


@router.get("/recommendations", summary="Recommend hotels by budget, rating, city, and travel type")
async def recommend(city: str | None = None, max_budget_inr: float | None = None, min_rating: float | None = None, travel_type: str | None = None):
    query = HotelRecommendationQuery(city=city, max_budget_inr=max_budget_inr, min_rating=min_rating, travel_type=travel_type)
    return await HotelController.recommend(query)


@router.get("/states", summary="States with hotel counts")
async def list_states():
    return await HotelController.list_states()


@router.get("/cities", summary="Cities with hotel counts (and how many are rated), optionally within a state")
async def list_cities(state: str | None = None, limit: int = Query(default=3000, ge=1, le=5000)):
    return await HotelController.list_cities(state, limit)


@router.get("/browse", summary="Browse hotels city-wise with filters; sort=best_rated|stars|name|price_low|price_high")
async def browse(
    state: str | None = None,
    city: str | None = None,
    q: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    min_stars: float | None = Query(default=None, ge=0, le=5),
    max_budget_inr: float | None = Query(default=None, gt=0),
    travel_type: str | None = None,
    sort: str = Query(default="best_rated", pattern="^(best_rated|stars|name|price_low|price_high)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
):
    return await HotelController.browse(
        page,
        page_size,
        state=state,
        city=city,
        q=q,
        min_rating=min_rating,
        min_stars=min_stars,
        max_budget_inr=max_budget_inr,
        travel_type=travel_type,
        sort=sort,
    )


@router.get("/demand-insights", summary="Aggregate booking-behavior benchmarks from the Hotel Booking Demand dataset")
async def demand_insights():
    return await HotelController.demand_insights()


@router.get("/city/{city}", summary="List hotels in a given city")
async def list_by_city(city: str, page: int = 1, page_size: int = 20):
    return await HotelController.list_by_city(city, page, page_size)


@router.get("/{hotel_id}", summary="Get a single hotel by ID")
async def get_hotel(hotel_id: str):
    return await HotelController.get_hotel(hotel_id)


@router.post("", summary="Add a new hotel listing (admin only)")
async def create_hotel(payload: HotelCreateRequest, _admin: User = Depends(get_current_admin_user)):
    return await HotelController.create_hotel(payload)


@router.patch("/{hotel_id}", summary="Update a hotel listing (admin only)")
async def update_hotel(hotel_id: str, payload: HotelUpdateRequest, _admin: User = Depends(get_current_admin_user)):
    return await HotelController.update_hotel(hotel_id, payload)


@router.delete("/{hotel_id}", summary="Remove a hotel listing (admin only)")
async def delete_hotel(hotel_id: str, _admin: User = Depends(get_current_admin_user)):
    return await HotelController.delete_hotel(hotel_id)
