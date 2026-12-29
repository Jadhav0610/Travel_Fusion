from app.core.exceptions import NotFoundException
from app.models.recommendation import TouristPlace
from app.models.search_history import SearchHistory
from app.models.user import User
from app.repositories.tourist_place_repository import TouristPlaceRepository

KNOWN_CATEGORIES = ["historical", "nature", "adventure", "religious", "museum", "shopping", "nightlife", "sightseeing"]


class TourismService:
    @staticmethod
    async def list_places(
        state: str | None,
        category: str | None,
        page: int,
        page_size: int,
        city: str | None = None,
        q: str | None = None,
        sort: str = "popular",
    ):
        return await TouristPlaceRepository.list_by_filters(
            state=state, category=category, page=page, page_size=page_size, city=city, q=q, sort=sort
        )

    @staticmethod
    async def list_states() -> list[dict]:
        return await TouristPlaceRepository.list_states(TourismService.HIDDEN_GEM_POPULARITY_CEILING)

    @staticmethod
    async def list_cities(state: str | None, limit: int) -> list[dict]:
        return await TouristPlaceRepository.list_cities(state, TourismService.HIDDEN_GEM_POPULARITY_CEILING, limit)

    @staticmethod
    async def category_counts(state: str | None, city: str | None, hidden_gems_only: bool) -> dict[str, int]:
        ceiling = TourismService.HIDDEN_GEM_POPULARITY_CEILING if hidden_gems_only else None
        return await TouristPlaceRepository.category_counts(state, city, ceiling)

    @staticmethod
    async def get_place(place_id: str) -> TouristPlace:
        place = await TouristPlaceRepository.get_by_id(place_id)
        if place is None:
            raise NotFoundException("Tourist place not found")
        return place

    @staticmethod
    async def get_personalized_recommendations(user: User, state: str | None = None, limit: int = 20) -> list[TouristPlace]:
        """Blends explicit travel_preferences with recent search history to bias category selection (Phase 9)."""
        preferred_categories: set[str] = set()

        style = user.travel_preferences.get("style", []) if user.travel_preferences else []
        for s in style:
            normalized = str(s).lower().strip()
            if normalized in KNOWN_CATEGORIES:
                preferred_categories.add(normalized)

        recent_searches = await SearchHistory.find(SearchHistory.user_id == str(user.id)).sort("-created_at").limit(10).to_list()
        for search in recent_searches:
            query_lower = search.query.lower()
            for category in KNOWN_CATEGORIES:
                if category in query_lower:
                    preferred_categories.add(category)

        if preferred_categories:
            items, _ = await TouristPlaceRepository.list_by_filters(
                state=state, categories=list(preferred_categories), page=1, page_size=limit
            )
            if items:
                return items

        # cold-start fallback: most popular places, optionally scoped to a state
        return await TouristPlaceRepository.get_by_state(state, limit=limit) if state else (
            await TouristPlaceRepository.list_by_filters(page=1, page_size=limit)
        )[0]

    # At or below this, a place isn't yet mainstream. For OpenStreetMap places, popularity is a
    # documentation score (see scripts/import_osm_attractions.py): 55 = covered by 3 or fewer Wikipedias.
    HIDDEN_GEM_POPULARITY_CEILING = 55.0

    @staticmethod
    async def hidden_gems(
        state: str | None,
        limit: int = 10,
        city: str | None = None,
        category: str | None = None,
        q: str | None = None,
        page: int = 1,
    ) -> tuple[list[TouristPlace], int]:
        return await TouristPlaceRepository.get_hidden_gems(
            state, TourismService.HIDDEN_GEM_POPULARITY_CEILING, limit, city=city, category=category, q=q, page=page
        )
