from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from loguru import logger

from app.configuration.settings import settings
from app.models.budget import Budget
from app.models.chat_history import ChatSession
from app.models.favorite import Favorite
from app.models.hotel import Hotel
from app.models.landmark import Landmark
from app.models.notification import Notification
from app.models.place import Place
from app.models.prediction import Prediction
from app.models.recommendation import Recommendation, TouristPlace
from app.models.review import Review
from app.models.route import RouteQuery
from app.models.search_history import SearchHistory
from app.models.trip import Trip
from app.models.user import User
from app.models.weather_cache import WeatherCache

DOCUMENT_MODELS = [
    User,
    Trip,
    Hotel,
    Landmark,
    Recommendation,
    TouristPlace,
    Budget,
    Prediction,
    Review,
    Favorite,
    ChatSession,
    Notification,
    SearchHistory,
    RouteQuery,
    WeatherCache,
    Place,
]

_client: AsyncIOMotorClient | None = None


async def connect_to_mongo() -> None:
    global _client
    # tz_aware=True makes Motor return timezone-aware (UTC) datetimes instead of naive ones —
    # without it, every datetime read back from Mongo is naive and breaks comparisons against
    # datetime.now(timezone.utc), which is used throughout (OTP/token expiry, caches, etc).
    _client = AsyncIOMotorClient(settings.MONGO_URI, tz_aware=True)
    database = _client[settings.MONGO_DB_NAME]
    await init_beanie(database=database, document_models=DOCUMENT_MODELS)
    logger.info(f"Connected to MongoDB database '{settings.MONGO_DB_NAME}'")


async def close_mongo_connection() -> None:
    if _client is not None:
        _client.close()
        logger.info("MongoDB connection closed")
