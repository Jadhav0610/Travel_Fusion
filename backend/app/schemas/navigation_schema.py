from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    origin_lat: float
    origin_lon: float
    destination_lat: float
    destination_lon: float
    profile: str = Field(default="driving-car", pattern="^(driving-car|foot-walking|cycling-regular)$")


class NearbyPOIRequest(BaseModel):
    latitude: float
    longitude: float
    category: str = Field(pattern="^(hotel|restaurant|hospital|petrol_pump|attraction)$")
    radius_meters: int = Field(default=2000, gt=0, le=10000)
