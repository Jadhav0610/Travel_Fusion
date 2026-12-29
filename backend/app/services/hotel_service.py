from app.core.exceptions import NotFoundException
from app.models.hotel import Hotel
from app.models.landmark import GeoPoint
from app.repositories.hotel_repository import HotelRepository
from app.schemas.hotel_schema import HotelCreateRequest, HotelRecommendationQuery, HotelUpdateRequest
from app.services.budget_calculator_service import BudgetCalculatorService
from app.services.hotel_osm_service import HotelOsmService


class HotelService:
    @staticmethod
    async def get_hotel(hotel_id: str) -> Hotel:
        hotel = await HotelRepository.get_by_id(hotel_id)
        if hotel is None:
            raise NotFoundException("Hotel not found")
        return hotel

    @staticmethod
    async def create_hotel(payload: HotelCreateRequest) -> Hotel:
        hotel = Hotel(**payload.model_dump())
        return await HotelRepository.create(hotel)

    @staticmethod
    async def update_hotel(hotel_id: str, payload: HotelUpdateRequest) -> Hotel:
        hotel = await HotelService.get_hotel(hotel_id)
        updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
        if updates:
            await HotelRepository.update(hotel, updates)
        return hotel

    @staticmethod
    async def delete_hotel(hotel_id: str) -> None:
        hotel = await HotelService.get_hotel(hotel_id)
        await HotelRepository.delete(hotel)

    @staticmethod
    async def recommend(query: HotelRecommendationQuery) -> list[Hotel]:
        if query.city:
            query.city = query.city.strip().title()
        curated = await HotelRepository.recommend(
            city=query.city,
            max_budget_inr=query.max_budget_inr,
            min_rating=query.min_rating,
            travel_type=query.travel_type,
        )
        if curated or not query.city:
            return curated

        # No admin-curated hotels for this city — fall back to real hotel names/locations from
        # OpenStreetMap (see hotel_osm_service.py). Fails soft: if OSM/Overpass is unreachable,
        # this just returns no results rather than 502ing the whole recommendations endpoint.
        try:
            return await HotelService._fetch_and_cache_osm_hotels(query.city, query.max_budget_inr)
        except Exception:
            return []

    @staticmethod
    async def _fetch_and_cache_osm_hotels(city: str, max_budget_inr: float | None) -> list[Hotel]:
        osm_hotels = await HotelOsmService.search_real_hotels(city)
        if not osm_hotels:
            return []

        estimated_price = BudgetCalculatorService.get_hotel_price_estimate(city)
        if max_budget_inr and estimated_price > max_budget_inr:
            return []

        state = await HotelOsmService.resolve_state(city)

        results = []
        for h in osm_hotels:
            existing = await HotelRepository.find_by_name_and_city(h["name"], city)
            if existing:
                results.append(existing)
                continue
            hotel = Hotel(
                name=h["name"],
                city=city,
                state=state,
                location=GeoPoint(latitude=h["latitude"], longitude=h["longitude"]),
                address=h.get("address"),
                osm_url=h.get("osm_url"),
                price_per_night_inr=estimated_price,
                stars=h["stars"],
                hotel_type=[],
                source="openstreetmap",
                price_is_estimated=True,
                is_available=True,
            )
            results.append(await HotelRepository.create(hotel))
        return results

    @staticmethod
    async def list_states() -> list[dict]:
        return await HotelRepository.list_states()

    @staticmethod
    async def list_cities(state: str | None, limit: int) -> list[dict]:
        return await HotelRepository.list_cities(state, limit)

    @staticmethod
    async def browse(**filters) -> tuple[list[Hotel], int]:
        return await HotelRepository.browse(**filters)

    @staticmethod
    async def refresh_guest_rating(hotel_id: str) -> None:
        """Recomputes a hotel's guest rating from its visible reviews (called on review create/delete/hide)."""
        from app.repositories.review_repository import ReviewRepository

        avg, count = await ReviewRepository.get_average_rating("hotel", hotel_id)
        await HotelRepository.set_guest_rating(hotel_id, avg, count)

    @staticmethod
    async def list_by_city(city: str, page: int, page_size: int) -> tuple[list[Hotel], int]:
        return await HotelRepository.list_by_city(city, page, page_size)
