from fastapi import APIRouter

from app.controllers.weather_controller import WeatherController

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get("", summary="Current weather + hourly/weekly forecast for a city or lat/lon")
async def get_weather(city: str | None = None, latitude: float | None = None, longitude: float | None = None):
    return await WeatherController.get_weather(city, latitude, longitude)
