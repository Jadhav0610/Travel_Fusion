from app.services.weather_service import WeatherService
from app.utils.response import success_response


class WeatherController:
    @staticmethod
    async def get_weather(city: str | None, latitude: float | None, longitude: float | None) -> dict:
        data = await WeatherService.get_current_and_forecast(city, latitude, longitude)
        return success_response(data)
