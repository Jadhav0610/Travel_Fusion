from datetime import datetime, timedelta, timezone

import httpx
from loguru import logger

from app.configuration.settings import settings
from app.core.exceptions import BadRequestException, ExternalServiceException
from app.models.landmark import GeoPoint
from app.models.weather_cache import WeatherCache

CACHE_TTL_MINUTES = 30
GEOCODE_URL = "https://api.openweathermap.org/geo/1.0/direct"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

RAIN_KEYWORDS = ("rain", "drizzle", "thunderstorm")


class WeatherService:
    @staticmethod
    def _require_api_key() -> str:
        if not settings.OPENWEATHER_API_KEY:
            raise ExternalServiceException(
                "Weather is not configured yet — set OPENWEATHER_API_KEY in backend/.env "
                "(get a free key at https://openweathermap.org/api)."
            )
        return settings.OPENWEATHER_API_KEY

    @staticmethod
    async def _geocode_city(city: str, api_key: str) -> GeoPoint:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(GEOCODE_URL, params={"q": city, "limit": 1, "appid": api_key})
        if resp.status_code == 401:
            # Distinguish this from "city not found" — a brand-new OpenWeatherMap key can take
            # up to ~2 hours to activate, and that 401 was getting mislabeled as a bad city name.
            raise ExternalServiceException(
                "OpenWeatherMap rejected the API key (401) — new keys can take up to ~2 hours "
                "to activate after signup. If it's been longer than that, double-check "
                "OPENWEATHER_API_KEY in backend/.env."
            )
        if resp.status_code != 200 or not resp.json():
            raise BadRequestException(f"Could not find a location matching '{city}'")
        result = resp.json()[0]
        return GeoPoint(latitude=result["lat"], longitude=result["lon"])

    @staticmethod
    def _build_travel_suggestion(condition_main: str, temp_c: float) -> str:
        condition_lower = condition_main.lower()
        if any(k in condition_lower for k in RAIN_KEYWORDS):
            return "Rain expected — carry an umbrella or raincoat, and check for waterlogging on outdoor routes."
        if temp_c >= 38:
            return "Very hot conditions — plan outdoor sightseeing for early morning or evening, and stay hydrated."
        if temp_c <= 5:
            return "Cold conditions — pack warm layers, especially for early morning or high-altitude spots."
        return "Weather looks favorable for outdoor sightseeing."

    @staticmethod
    def _build_alerts(condition_main: str, wind_speed: float, temp_c: float) -> list[str]:
        alerts = []
        if any(k in condition_main.lower() for k in RAIN_KEYWORDS):
            alerts.append("Rain alert: outdoor activities may be disrupted.")
        if wind_speed >= 15:
            alerts.append("High wind alert: exercise caution near coastal or elevated areas.")
        if temp_c >= 42:
            alerts.append("Extreme heat alert: avoid prolonged sun exposure between 12 PM - 4 PM.")
        return alerts

    @staticmethod
    async def get_current_and_forecast(city: str | None, latitude: float | None, longitude: float | None) -> dict:
        api_key = WeatherService._require_api_key()

        if latitude is None or longitude is None:
            if not city:
                raise BadRequestException("Provide either a city name or latitude/longitude")
            location = await WeatherService._geocode_city(city, api_key)
            latitude, longitude = location.latitude, location.longitude

        location_key = city.lower().strip() if city else f"{round(latitude, 2)},{round(longitude, 2)}"

        cached = await WeatherCache.find_one(WeatherCache.location_key == location_key)
        if cached and (datetime.now(timezone.utc) - cached.fetched_at.replace(tzinfo=timezone.utc)) < timedelta(minutes=CACHE_TTL_MINUTES):
            return {
                "current": cached.current,
                "hourly_forecast": cached.hourly_forecast,
                "weekly_forecast": cached.weekly_forecast,
                "cached": True,
            }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                current_resp = await client.get(
                    CURRENT_WEATHER_URL, params={"lat": latitude, "lon": longitude, "appid": api_key, "units": "metric"}
                )
                forecast_resp = await client.get(
                    FORECAST_URL, params={"lat": latitude, "lon": longitude, "appid": api_key, "units": "metric"}
                )
        except httpx.HTTPError as exc:
            raise ExternalServiceException(f"Weather service is unreachable: {exc}")

        if current_resp.status_code != 200:
            raise ExternalServiceException(f"OpenWeatherMap error: {current_resp.text}")

        current_data = current_resp.json()
        condition_main = current_data["weather"][0]["main"]
        temp_c = current_data["main"]["temp"]

        current = {
            "temperature_c": temp_c,
            "feels_like_c": current_data["main"]["feels_like"],
            "humidity_percent": current_data["main"]["humidity"],
            "wind_speed_mps": current_data["wind"]["speed"],
            "condition": condition_main,
            "condition_description": current_data["weather"][0]["description"],
            "sunrise": datetime.fromtimestamp(current_data["sys"]["sunrise"], tz=timezone.utc).isoformat(),
            "sunset": datetime.fromtimestamp(current_data["sys"]["sunset"], tz=timezone.utc).isoformat(),
            "travel_suggestion": WeatherService._build_travel_suggestion(condition_main, temp_c),
            "alerts": WeatherService._build_alerts(condition_main, current_data["wind"]["speed"], temp_c),
        }

        hourly_forecast = []
        weekly_by_date: dict[str, list[dict]] = {}
        if forecast_resp.status_code == 200:
            for entry in forecast_resp.json().get("list", []):
                point = {
                    "datetime": entry["dt_txt"],
                    "temperature_c": entry["main"]["temp"],
                    "condition": entry["weather"][0]["main"],
                    "rain_probability_percent": round(entry.get("pop", 0) * 100, 1),
                }
                if len(hourly_forecast) < 8:  # next ~24h at 3h steps
                    hourly_forecast.append(point)
                date_key = entry["dt_txt"].split(" ")[0]
                weekly_by_date.setdefault(date_key, []).append(point["temperature_c"])

        weekly_forecast = [
            {"date": date, "avg_temperature_c": round(sum(temps) / len(temps), 1), "min_c": round(min(temps), 1), "max_c": round(max(temps), 1)}
            for date, temps in list(weekly_by_date.items())[:7]
        ]

        if cached:
            cached.current = current
            cached.hourly_forecast = hourly_forecast
            cached.weekly_forecast = weekly_forecast
            cached.fetched_at = datetime.now(timezone.utc)
            await cached.save()
        else:
            await WeatherCache(
                location_key=location_key,
                location=GeoPoint(latitude=latitude, longitude=longitude),
                current=current,
                hourly_forecast=hourly_forecast,
                weekly_forecast=weekly_forecast,
                fetched_at=datetime.now(timezone.utc),
            ).insert()

        return {"current": current, "hourly_forecast": hourly_forecast, "weekly_forecast": weekly_forecast, "cached": False}
