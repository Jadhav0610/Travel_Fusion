from pydantic import BaseModel


class WeatherQuery(BaseModel):
    city: str | None = None
    latitude: float | None = None
    longitude: float | None = None
