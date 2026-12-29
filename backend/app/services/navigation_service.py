import httpx

from app.configuration.settings import settings
from app.core.exceptions import ExternalServiceException
from app.models.landmark import GeoPoint
from app.models.route import RouteQuery
from app.repositories.place_repository import PlaceRepository
from app.schemas.navigation_schema import NearbyPOIRequest, RouteRequest

ORS_DIRECTIONS_URL = "https://api.openrouteservice.org/v2/directions/{profile}"

# OpenStreetMap Overpass API needs no key — used for "nearby X" lookups (hospitals, petrol pumps,
# hotels, restaurants, attractions) around a point, independent of the ORS routing key.
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_USER_AGENT = "TravelFusion/1.0 (educational travel-planning project)"

CATEGORY_TO_OSM_TAG = {
    "hotel": ("tourism", "hotel"),
    "restaurant": ("amenity", "restaurant"),
    "hospital": ("amenity", "hospital"),
    "petrol_pump": ("amenity", "fuel"),
    "attraction": ("tourism", "attraction"),
}


class NavigationService:
    @staticmethod
    def _require_ors_key() -> str:
        if not settings.OPENROUTESERVICE_API_KEY:
            raise ExternalServiceException(
                "Navigation is not configured yet — set OPENROUTESERVICE_API_KEY in backend/.env "
                "(get a free key at https://openrouteservice.org/dev/#/signup)."
            )
        return settings.OPENROUTESERVICE_API_KEY

    @staticmethod
    async def get_route(user_id: str | None, request: RouteRequest) -> RouteQuery:
        api_key = NavigationService._require_ors_key()

        # POST (not GET) — ORS's GET endpoint always returns GeoJSON (features[]), while POST
        # returns the classic format (routes[] with an encoded polyline in `geometry`), which is
        # what the parsing below and the frontend's decodePolyline() both expect.
        body = {
            "coordinates": [
                [request.origin_lon, request.origin_lat],
                [request.destination_lon, request.destination_lat],
            ]
        }
        url = ORS_DIRECTIONS_URL.format(profile=request.profile)

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, json=body, headers={"Authorization": api_key})
        except httpx.HTTPError as exc:
            raise ExternalServiceException(f"Navigation service is unreachable: {exc}")

        if resp.status_code != 200:
            raise ExternalServiceException(f"OpenRouteService error: {resp.text}")

        data = resp.json()
        route = data["routes"][0]
        steps = [
            {"instruction": step["instruction"], "distance_m": step["distance"], "duration_s": step["duration"]}
            for segment in route.get("segments", [])
            for step in segment.get("steps", [])
        ]

        route_query = RouteQuery(
            user_id=user_id,
            origin=GeoPoint(latitude=request.origin_lat, longitude=request.origin_lon),
            destination=GeoPoint(latitude=request.destination_lat, longitude=request.destination_lon),
            profile=request.profile,
            distance_km=round(route["summary"]["distance"] / 1000, 2),
            duration_minutes=round(route["summary"]["duration"] / 60, 1),
            polyline=route["geometry"],
            steps=steps,
        )
        return await route_query.insert()

    @staticmethod
    async def find_nearby(request: NearbyPOIRequest) -> list[dict]:
        # Prefer the all-India OSM import in the `places` collection (scripts/import_osm_places.py):
        # instant, works when Overpass is down, and covers ways/relations too. Fall back to a live
        # Overpass query when nothing has been imported around this point.
        local = await PlaceRepository.nearby(
            request.latitude, request.longitude, request.category, request.radius_meters, limit=50
        )
        if local:
            return [
                {
                    "name": d["name"],
                    "latitude": d["latitude"],
                    "longitude": d["longitude"],
                    "category": request.category,
                    "address": d.get("address"),
                }
                for d in local
            ]

        tag_key, tag_value = CATEGORY_TO_OSM_TAG[request.category]
        query = f"""
        [out:json][timeout:15];
        node["{tag_key}"="{tag_value}"](around:{request.radius_meters},{request.latitude},{request.longitude});
        out center 30;
        """

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(
                    OVERPASS_URL, data={"data": query}, headers={"User-Agent": OVERPASS_USER_AGENT}
                )
        except httpx.HTTPError as exc:
            raise ExternalServiceException(f"Places lookup is unreachable: {exc}")

        if resp.status_code != 200:
            raise ExternalServiceException(f"Overpass API error: {resp.text}")

        elements = resp.json().get("elements", [])
        return [
            {
                "name": el.get("tags", {}).get("name", "Unnamed"),
                "latitude": el["lat"],
                "longitude": el["lon"],
                "category": request.category,
                "address": el.get("tags", {}).get("addr:street"),
            }
            for el in elements
            if el.get("tags", {}).get("name")
        ]
